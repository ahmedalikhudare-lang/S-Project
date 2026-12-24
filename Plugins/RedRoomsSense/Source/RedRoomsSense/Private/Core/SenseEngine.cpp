#include "SenseEngine.h"
#include <chrono>
#include <cstring>

namespace rrsense
{
double SenseEngine::Now()
{
	return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}

SenseEngine::~SenseEngine() { Stop(); }

bool SenseEngine::Start(const FaceTracker::Path& RuntimeLibrary, const FaceTracker::Path& Detector, const FaceTracker::Path& Landmarks, int CameraIndex)
{
	if (Running) return true;
	std::string Error;
	Face.~FaceTracker();
	new (&Face) FaceTracker();
	if (!Face.Load(RuntimeLibrary, Detector, Landmarks, Error)) { SetError(Error); return false; }
	SetError("");
	Running = true;
	ThinkThread = std::thread([this] { ThinkLoop(); });
	CameraThread = std::thread([this, CameraIndex] { CameraLoop(CameraIndex); });
	SoundThread = std::thread([this] { SoundLoop(); });
	return true;
}

void SenseEngine::Stop()
{
	{
		std::lock_guard<std::mutex> Guard(PictureLock);
		Running = false;
	}
	PictureReady.notify_all();
	for (std::thread* T : {&CameraThread, &SoundThread, &ThinkThread}) if (T->joinable()) T->join();
}

void SenseEngine::PushPicture(const unsigned char* Data, int W, int H, int Stride)
{
	{
		// only the newest picture is kept: a slow moment skips pictures instead of building a delay
		std::lock_guard<std::mutex> Guard(PictureLock);
		Latest.Bgra.resize(size_t(W) * size_t(H) * 4);
		for (int Y = 0; Y < H; ++Y)
			std::memcpy(Latest.Bgra.data() + size_t(Y) * size_t(W) * 4, Data + ptrdiff_t(Y) * Stride, size_t(W) * 4);
		Latest.W = W; Latest.H = H;
		Latest.Time = Now();
		++Latest.Number;
	}
	PictureReady.notify_one();
}

bool SenseEngine::TakePicture(Picture& Out)
{
	std::lock_guard<std::mutex> Guard(PictureLock);
	if (Latest.Number == Out.Number || Latest.Bgra.empty()) return false;
	Out = Latest;
	return true;
}

void SenseEngine::PushSound(float Db, float Seconds)
{
	std::lock_guard<std::mutex> Guard(StateLock);
	Tracker.OnSound(Now(), Db, Seconds);
	Watch.Update(Now(), Tracker.S);
}

void SenseEngine::ThinkLoop()
{
	Picture Pic;
	MotionMeter Motion;
	double Last = 0;
	while (Running)
	{
		{
			std::unique_lock<std::mutex> Guard(PictureLock);
			PictureReady.wait_for(Guard, std::chrono::milliseconds(200), [&] { return !Running || Latest.Number != Pic.Number; });
			if (!Running) return;
			if (Latest.Number == Pic.Number) continue;
			Pic = Latest;
		}
		const double Begin = Now();
		const FaceReading Reading = Face.Process(Pic.Bgra.data(), Pic.W, Pic.H, Pic.W * 4);
		const float Moved = Motion.Update(Pic.Bgra.data(), Pic.W, Pic.H, Pic.W * 4);
		const double End = Now();
		std::lock_guard<std::mutex> Guard(StateLock);
		Tracker.OnFrame(Pic.Time, Reading, Moved);
		Watch.Update(End, Tracker.S);
		auto Smooth = [](float& V, double New) { V = V <= 0 ? float(New) : V + (float(New) - V) * 0.1f; };
		if (Last > 0) Smooth(Stats.CameraFps, 1.0 / std::max(Pic.Time - Last, 0.001));
		Smooth(Stats.ProcessMs, (End - Begin) * 1000);
		Smooth(Stats.DelayMs, (End - Pic.Time) * 1000);
		Stats.Width = Pic.W; Stats.Height = Pic.H;
		Last = Pic.Time;
	}
}

Signals SenseEngine::GetSignals()
{
	std::lock_guard<std::mutex> Guard(StateLock);
	Tracker.Tick(Now());
	return Tracker.S;
}
Health SenseEngine::GetHealth()
{
	std::lock_guard<std::mutex> Guard(StateLock);
	Tracker.Tick(Now());
	Health H = Stats;
	if (!Tracker.S.CameraOk) H.CameraFps = 0;
	return H;
}
RuleState SenseEngine::GetRuleState()
{
	std::lock_guard<std::mutex> Guard(StateLock);
	Tracker.Tick(Now());
	return Watch.Update(Now(), Tracker.S);
}
void SenseEngine::BeginRule(Rule R, float Grace) { std::lock_guard<std::mutex> Guard(StateLock); Watch.Begin(R, Now(), Grace); }
void SenseEngine::EndRule() { std::lock_guard<std::mutex> Guard(StateLock); Watch.End(); }
void SenseEngine::ResetCounters() { std::lock_guard<std::mutex> Guard(StateLock); Tracker.ResetCounters(); }
void SenseEngine::ResetPlayer() { std::lock_guard<std::mutex> Guard(StateLock); Tracker.ResetPlayer(); }
void SenseEngine::SetError(const std::string& Text) { std::lock_guard<std::mutex> Guard(StateLock); Stats.Error = Text; }
}
