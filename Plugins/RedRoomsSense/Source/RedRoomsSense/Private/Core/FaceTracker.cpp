#include "FaceTracker.h"
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#else
#include <dlfcn.h>
#endif
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4668 4191 5039)
#endif
#include "onnxruntime_c_api.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

namespace rrsense
{
namespace
{
struct Roi { float Cx = 0, Cy = 0, Size = 0, Angle = 0; };
constexpr int DetSize = 128, MeshSize = 256, PointCount = 478;
constexpr int RightEye[6] = {33, 160, 158, 133, 153, 144};
constexpr int LeftEye[6] = {362, 385, 387, 263, 373, 380};
}

struct FaceTracker::Impl
{
	const OrtApi* Api = nullptr;
	OrtEnv* Env = nullptr;
	OrtSessionOptions* Options = nullptr;
	OrtMemoryInfo* Memory = nullptr;
	struct Net
	{
		OrtSession* Session = nullptr;
		std::string In;
		std::vector<std::string> Out;
	} Detector, Mesh;
	std::vector<float> Anchors, DetInput, MeshInput, Pts;
	Roi Track;
	bool Tracking = false;
	std::string Err;

	bool Ok(OrtStatus* Status)
	{
		if (!Status) return true;
		Err = Api->GetErrorMessage(Status);
		Api->ReleaseStatus(Status);
		return false;
	}

	~Impl()
	{
		if (!Api) return;
		if (Detector.Session) Api->ReleaseSession(Detector.Session);
		if (Mesh.Session) Api->ReleaseSession(Mesh.Session);
		if (Memory) Api->ReleaseMemoryInfo(Memory);
		if (Options) Api->ReleaseSessionOptions(Options);
		if (Env) Api->ReleaseEnv(Env);
	}

	bool Open(const Path& File, Net& N)
	{
		if (!Ok(Api->CreateSession(Env, File.c_str(), Options, &N.Session))) return false;
		OrtAllocator* Alloc = nullptr;
		if (!Ok(Api->GetAllocatorWithDefaultOptions(&Alloc))) return false;
		char* Name = nullptr;
		if (!Ok(Api->SessionGetInputName(N.Session, 0, Alloc, &Name))) return false;
		N.In = Name;
		Ok(Api->AllocatorFree(Alloc, Name));
		size_t Count = 0;
		if (!Ok(Api->SessionGetOutputCount(N.Session, &Count))) return false;
		for (size_t I = 0; I < Count; ++I)
		{
			if (!Ok(Api->SessionGetOutputName(N.Session, I, Alloc, &Name))) return false;
			N.Out.push_back(Name);
			Ok(Api->AllocatorFree(Alloc, Name));
		}
		return true;
	}

	// Runs a model on a square picture and copies its outputs.
	bool Run(Net& N, std::vector<float>& Input, int Size, std::vector<std::vector<float>>& Outputs)
	{
		const int64_t Shape[4] = {1, Size, Size, 3};
		OrtValue* In = nullptr;
		if (!Ok(Api->CreateTensorWithDataAsOrtValue(Memory, Input.data(), Input.size() * sizeof(float), Shape, 4,
			ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT, &In))) return false;
		std::vector<const char*> Names;
		for (const std::string& Name : N.Out) Names.push_back(Name.c_str());
		std::vector<OrtValue*> Out(Names.size(), nullptr);
		const char* InName = N.In.c_str();
		const OrtValue* InConst = In;
		const bool Ran = Ok(Api->Run(N.Session, nullptr, &InName, &InConst, 1, Names.data(), Names.size(), Out.data()));
		Outputs.assign(Out.size(), {});
		bool Good = Ran;
		for (size_t I = 0; I < Out.size(); ++I)
		{
			if (!Out[I]) continue;
			OrtTensorTypeAndShapeInfo* Info = nullptr;
			size_t Total = 0;
			float* Data = nullptr;
			if (Ok(Api->GetTensorTypeAndShape(Out[I], &Info)))
			{
				Good = Ok(Api->GetTensorShapeElementCount(Info, &Total)) && Good;
				Api->ReleaseTensorTypeAndShapeInfo(Info);
			}
			if (Ok(Api->GetTensorMutableData(Out[I], reinterpret_cast<void**>(&Data))) && Data) Outputs[I].assign(Data, Data + Total);
			Api->ReleaseValue(Out[I]);
		}
		Api->ReleaseValue(In);
		return Good;
	}

	// Cuts a turned square out of the picture and scales it, as RGB floats.
	static void Crop(const unsigned char* Src, int W, int H, int Stride, const Roi& R, int Size, float Mul, float Add, std::vector<float>& Dst)
	{
		Dst.resize(size_t(Size) * size_t(Size) * 3);
		const float C = std::cos(R.Angle), S = std::sin(R.Angle), Step = R.Size / float(Size);
		float* D = Dst.data();
		for (int Y = 0; Y < Size; ++Y)
			for (int X = 0; X < Size; ++X, D += 3)
			{
				const float U = (float(X) + 0.5f - float(Size) / 2) * Step, V = (float(Y) + 0.5f - float(Size) / 2) * Step;
				const float Px = R.Cx + U * C - V * S - 0.5f, Py = R.Cy + U * S + V * C - 0.5f;
				if (Px < 0 || Py < 0 || Px >= float(W - 1) || Py >= float(H - 1)) { D[0] = D[1] = D[2] = Add; continue; }
				const int X0 = int(Px), Y0 = int(Py);
				const float Fx = Px - float(X0), Fy = Py - float(Y0);
				const unsigned char* A = Src + size_t(Y0) * size_t(Stride) + size_t(X0) * 4;
				const unsigned char* B = A + Stride;
				for (int K = 0; K < 3; ++K)
				{
					const int Ch = 2 - K;   // the picture is BGRA
					const float Top = float(A[Ch]) * (1 - Fx) + float(A[Ch + 4]) * Fx, Bot = float(B[Ch]) * (1 - Fx) + float(B[Ch + 4]) * Fx;
					D[K] = (Top * (1 - Fy) + Bot * Fy) * Mul + Add;
				}
			}
	}

	bool Detect(const unsigned char* Src, int W, int H, int Stride, Roi& Found)
	{
		Roi Full;
		Full.Cx = float(W) / 2; Full.Cy = float(H) / 2; Full.Size = float(std::max(W, H));
		Crop(Src, W, H, Stride, Full, DetSize, 1 / 127.5f, -1.f, DetInput);
		std::vector<std::vector<float>> Out;
		if (!Run(Detector, DetInput, DetSize, Out) || Out.size() < 2) return false;
		if (Out[0].size() < Out[1].size()) std::swap(Out[0], Out[1]);
		if (Out[0].size() != 896 * 16 || Out[1].size() != 896) return false;
		size_t Best = 0;
		for (size_t I = 1; I < 896; ++I) if (Out[1][I] > Out[1][Best]) Best = I;
		if (Out[1][Best] < 0.4f) return false;   // a raw score: 0.4 is about 60 percent sure
		const float* B = &Out[0][Best * 16];
		const float Ax = Anchors[Best * 2], Ay = Anchors[Best * 2 + 1];
		auto ToX = [&](float V) { return (V / DetSize + Ax - 0.5f) * Full.Size + Full.Cx; };
		auto ToY = [&](float V) { return (V / DetSize + Ay - 0.5f) * Full.Size + Full.Cy; };
		Found.Cx = ToX(B[0]); Found.Cy = ToY(B[1]);
		Found.Size = std::max(B[2], B[3]) / DetSize * Full.Size * 1.5f;
		Found.Angle = std::atan2(ToY(B[7]) - ToY(B[5]), ToX(B[6]) - ToX(B[4]));
		return Found.Size > 20;
	}

	bool Landmarks(const unsigned char* Src, int W, int H, int Stride, const Roi& R)
	{
		Crop(Src, W, H, Stride, R, MeshSize, 1 / 255.f, 0.f, MeshInput);
		std::vector<std::vector<float>> Out;
		if (!Run(Mesh, MeshInput, MeshSize, Out) || Out.size() < 2) return false;
		if (Out[0].size() != PointCount * 3 || Out[1].empty() || Out[1][0] < 0.5f) return false;
		const float C = std::cos(R.Angle), S = std::sin(R.Angle), Step = R.Size / MeshSize;
		Pts.resize(PointCount * 2);
		for (size_t I = 0; I < PointCount; ++I)
		{
			const float U = (Out[0][I * 3] - MeshSize / 2.f) * Step, V = (Out[0][I * 3 + 1] - MeshSize / 2.f) * Step;
			Pts[I * 2] = R.Cx + U * C - V * S;
			Pts[I * 2 + 1] = R.Cy + U * S + V * C;
		}
		return true;
	}

	float Dist(int A, int B) const
	{
		return std::hypot(Pts[size_t(A) * 2] - Pts[size_t(B) * 2], Pts[size_t(A) * 2 + 1] - Pts[size_t(B) * 2 + 1]);
	}
	float EyeRatio(const int (&E)[6]) const { return (Dist(E[1], E[5]) + Dist(E[2], E[4])) / std::max(2 * Dist(E[0], E[3]), 1.f); }
};

FaceTracker::FaceTracker() : M(new Impl) {}
FaceTracker::~FaceTracker() = default;
const std::vector<float>& FaceTracker::Points() const { return M->Pts; }

bool FaceTracker::Load(const Path& RuntimeLibrary, const Path& DetectorModel, const Path& LandmarkModel, std::string& Error)
{
	using GetBase = const OrtApiBase*(ORT_API_CALL*)();
#ifdef _WIN32
	const HMODULE Lib = LoadLibraryExW(RuntimeLibrary.c_str(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
	const GetBase Base = Lib ? reinterpret_cast<GetBase>(reinterpret_cast<void*>(GetProcAddress(Lib, "OrtGetApiBase"))) : nullptr;
#else
	void* Lib = dlopen(RuntimeLibrary.c_str(), RTLD_NOW);
	const GetBase Base = Lib ? reinterpret_cast<GetBase>(dlsym(Lib, "OrtGetApiBase")) : nullptr;
#endif
	if (!Base) { Error = "ONNX Runtime library was not found"; return false; }
	M->Api = Base()->GetApi(ORT_API_VERSION);
	if (!M->Api) { Error = "ONNX Runtime library is too old"; return false; }
	const bool Good = M->Ok(M->Api->CreateEnv(ORT_LOGGING_LEVEL_ERROR, "rrsense", &M->Env))
		&& M->Ok(M->Api->CreateSessionOptions(&M->Options))
		// two threads and no busy waiting: the game keeps the rest of the processor
		&& M->Ok(M->Api->SetIntraOpNumThreads(M->Options, 2))
		&& M->Ok(M->Api->AddSessionConfigEntry(M->Options, "session.intra_op.allow_spinning", "0"))
		&& M->Ok(M->Api->SetSessionGraphOptimizationLevel(M->Options, ORT_ENABLE_ALL))
		&& M->Ok(M->Api->CreateCpuMemoryInfo(OrtArenaAllocator, OrtMemTypeDefault, &M->Memory))
		&& M->Open(DetectorModel, M->Detector) && M->Open(LandmarkModel, M->Mesh);
	if (!Good) { Error = M->Err; return false; }
	// the detector's fixed grid: 16x16 cells with 2 boxes each, then 8x8 cells with 6
	for (const int Grid : {16, 8})
		for (int Y = 0; Y < Grid; ++Y)
			for (int X = 0; X < Grid; ++X)
				for (int K = 0; K < (Grid == 16 ? 2 : 6); ++K)
				{
					M->Anchors.push_back((float(X) + 0.5f) / float(Grid));
					M->Anchors.push_back((float(Y) + 0.5f) / float(Grid));
				}
	return true;
}

FaceReading FaceTracker::Process(const unsigned char* Bgra, int W, int H, int Stride)
{
	FaceReading F;
	// while the face is followed only the second model runs; the first one is for finding it again
	bool Good = M->Tracking && M->Landmarks(Bgra, W, H, Stride, M->Track);
	if (!Good)
	{
		Roi R;
		Good = M->Detect(Bgra, W, H, Stride, R) && M->Landmarks(Bgra, W, H, Stride, R);
	}
	M->Tracking = Good;
	if (!Good) { M->Pts.clear(); return F; }

	const std::vector<float>& P = M->Pts;
	float X0 = P[0], X1 = P[0], Y0 = P[1], Y1 = P[1];
	for (size_t I = 0; I < P.size(); I += 2)
	{
		X0 = std::min(X0, P[I]); X1 = std::max(X1, P[I]);
		Y0 = std::min(Y0, P[I + 1]); Y1 = std::max(Y1, P[I + 1]);
	}
	M->Track.Cx = (X0 + X1) / 2;
	M->Track.Cy = (Y0 + Y1) / 2;
	M->Track.Size = std::max(X1 - X0, Y1 - Y0) * 1.5f;
	M->Track.Angle = std::atan2(P[263 * 2 + 1] - P[33 * 2 + 1], P[263 * 2] - P[33 * 2]);
	if (M->Track.Size < 20) M->Tracking = false;

	F.Found = true;
	F.X = M->Track.Cx / float(W); F.Y = M->Track.Cy / float(H);
	F.W = (X1 - X0) / float(W); F.H = (Y1 - Y0) / float(H);
	F.EyeOpen = (M->EyeRatio(RightEye) + M->EyeRatio(LeftEye)) / 2;
	return F;
}
}
