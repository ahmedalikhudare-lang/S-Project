// Checks the sensor without a camera: rules on made-up readings, and the face models on a photo.
// usage: tests <plugin folder> <libonnxruntime.so> [photo.bgra width height]
#include "SenseEngine.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <random>
using namespace rrsense;

static int Failed = 0;
#define CHECK(X) do { const bool R_ = (X); std::printf("%s  %s\n", R_ ? "ok  " : "FAIL", #X); if (!R_) ++Failed; } while (0)

struct Sim
{
	SignalTracker K; RuleWatch W; double T = 100; std::mt19937 Rng{7}; float Fps = 30;
	std::normal_distribution<float> N{0, 1};
	float Eye = 0.30f, X = 0.5f, Y = 0.5f, Motion = 0.5f, Db = -60; bool Face = true;
	void Run(float Seconds)
	{
		const double End = T + Seconds;
		while (T < End)
		{
			T += 1 / Fps;
			FaceReading F; F.Found = Face; F.EyeOpen = Eye + N(Rng) * 0.008f; F.X = X + N(Rng) * 0.0008f; F.Y = Y + N(Rng) * 0.0008f; F.W = 0.2f; F.H = 0.35f;
			K.OnFrame(T, F, Motion);
			K.OnSound(T, Db + N(Rng), 1 / Fps);
			W.Update(T, K.S);
		}
	}
	float TimeToBreak(float Max) { const double B = T; while (T - B < Max && W.State != RuleState::Broken) Run(0.001f); return W.State == RuleState::Broken ? float(T - B) : -1; }
};

int main(int Argc, char** Argv)
{
	for (const float Fps : {30.f, 15.f})
	{
		std::printf("--- at %.0f pictures a second\n", Fps);
		auto Make = [&] { Sim S; S.Fps = Fps; S.Run(4); return S; };
		{ Sim S = Make(); for (int I = 0; I < 5; ++I) { S.Eye = 0.12f; S.Run(0.15f); S.Eye = 0.3f; S.Run(1); } CHECK(S.K.S.Blinks == 5); CHECK(S.K.S.Jumps == 0); }
		{ Sim S = Make(); S.Eye = 0.1f; S.Run(20); CHECK(S.K.S.EyesClosed); S.Eye = 0.3f; S.Run(0.3f); CHECK(!S.K.S.EyesClosed); CHECK(S.K.S.Blinks == 0); }
		{ Sim S = Make(); S.W.Begin(Rule::Father, S.T, 1); S.Run(8); CHECK(S.W.State == RuleState::Watching);
		  const double B = S.T; while (S.T - B < 1 && S.W.State != RuleState::Broken) { S.X += 0.3f / S.Fps; S.Run(0.001f); } std::printf("      moving caught in %.0f ms\n", (S.T - B) * 1000); CHECK(S.W.State == RuleState::Broken && S.T - B < 0.45); }
		{ Sim S = Make(); S.W.Begin(Rule::Father, S.T, 1); S.Run(3); S.Db = -25; const float D = S.TimeToBreak(1); std::printf("      voice caught in %.0f ms\n", D * 1000); CHECK(D > 0 && D < 0.45f); }
		{ Sim S = Make(); S.W.Begin(Rule::Mother, S.T, 1.5f); S.Run(0.5f); S.Face = false; S.Run(5); CHECK(S.W.State == RuleState::Watching); S.Face = true; const float D = S.TimeToBreak(1); std::printf("      face caught in %.0f ms\n", D * 1000); CHECK(D > 0 && D < 0.35f); }
		{ Sim S = Make(); S.W.Begin(Rule::Child, S.T, 1.5f); S.Run(0.5f); S.Eye = 0.1f; S.Run(6); CHECK(S.W.State == RuleState::Watching); S.Eye = 0.3f; const float D = S.TimeToBreak(1); std::printf("      open eyes caught in %.0f ms\n", D * 1000); CHECK(D > 0 && D < 0.35f); }
		{ Sim S = Make(); S.W.Begin(Rule::Child, S.T, 1); S.Face = false; S.Run(4); CHECK(S.W.State == RuleState::Watching); }
		{ Sim S = Make(); S.W.Begin(Rule::Father, S.T, 1); S.K.Tick(S.T + 3); S.W.Update(S.T + 3, S.K.S); CHECK(S.W.State == RuleState::NoDevice); }
		{ Sim S = Make(); for (int I = 0; I < 4; ++I) { S.Db = -28; S.Run(0.9f); S.Db = -60; S.Run(0.7f); } CHECK(S.K.S.Phrases == 4); }
		{ Sim S = Make(); for (int I = 0; I < 3; ++I) { S.Y = 0.36f; S.Run(0.3f); S.Y = 0.5f; S.Run(0.6f); } CHECK(S.K.S.Jumps == 3); }
	}
	{
		MotionMeter M; std::vector<unsigned char> A(640 * 480 * 4);
		std::mt19937 R(1); for (int Y = 0; Y < 480; ++Y) for (int X = 0; X < 640; ++X) for (int C = 0; C < 4; ++C) A[size_t(Y * 640 + X) * 4 + size_t(C)] = (unsigned char)(60 + 60 * ((X / 40 + Y / 40) % 2));
		M.Update(A.data(), 640, 480, 2560); std::vector<unsigned char> B(A); for (auto& V : B) V = (unsigned char)(V * 1.5);
		const float Light = M.Update(B.data(), 640, 480, 2560); std::vector<unsigned char> C(B); std::rotate(C.begin(), C.begin() + 20 * 4, C.end());
		const float Move = M.Update(C.data(), 640, 480, 2560); std::printf("light change %.2f, real movement %.2f\n", Light, Move); CHECK(Light < 1); CHECK(Move > 5);
	}
	if (Argc >= 6)
	{
		const std::string Dir = Argv[1]; const int W = std::atoi(Argv[4]), H = std::atoi(Argv[5]);
		std::ifstream In(Argv[3], std::ios::binary); std::vector<char> Raw((std::istreambuf_iterator<char>(In)), {});
		const unsigned char* Pic = reinterpret_cast<unsigned char*>(Raw.data());
		FaceTracker F; std::string Error;
		CHECK(F.Load(Argv[2], Dir + "/Models/face_detector.onnx", Dir + "/Models/face_landmarks.onnx", Error)); std::printf("%s\n", Error.c_str());
		FaceReading R = F.Process(Pic, W, H, W * 4);
		std::printf("face %d at %.2f,%.2f size %.2fx%.2f eyes %.3f\n", R.Found, R.X, R.Y, R.W, R.H, R.EyeOpen); CHECK(R.Found);
		std::ofstream Out("points.txt"); for (size_t I = 0; I < F.Points().size(); I += 2) Out << F.Points()[I] << ' ' << F.Points()[I + 1] << '\n';
		auto B = std::chrono::steady_clock::now(); for (int I = 0; I < 200; ++I) R = F.Process(Pic, W, H, W * 4);
		std::printf("one picture: %.1f ms while following\n", std::chrono::duration<double>(std::chrono::steady_clock::now() - B).count() * 5); CHECK(R.Found);
		std::vector<unsigned char> Empty(Raw.size(), 60); CHECK(!F.Process(Empty.data(), W, H, W * 4).Found); CHECK(!F.Process(Empty.data(), W, H, W * 4).Found);
		B = std::chrono::steady_clock::now(); for (int I = 0; I < 200; ++I) F.Process(Empty.data(), W, H, W * 4);
		std::printf("one picture: %.1f ms while searching\n", std::chrono::duration<double>(std::chrono::steady_clock::now() - B).count() * 5);
		SenseEngine E; CHECK(E.Start(Argv[2], Dir + "/Models/face_detector.onnx", Dir + "/Models/face_landmarks.onnx"));
		for (int I = 0; I < 60; ++I) { E.PushPicture(Pic, W, H, W * 4); std::this_thread::sleep_for(std::chrono::milliseconds(33)); }
		const Health Hl = E.GetHealth(); std::printf("engine: %.1f fps, delay %.1f ms\n", Hl.CameraFps, Hl.DelayMs); CHECK(E.GetSignals().FaceVisible); CHECK(Hl.CameraFps > 27); E.Stop();
	}
	std::printf(Failed ? "\n%d FAILED\n" : "\nALL PASSED\n", Failed);
	return Failed != 0;
}
