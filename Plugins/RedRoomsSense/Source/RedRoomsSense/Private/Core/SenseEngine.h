// Owns the camera, the microphone and the threads. The game only asks it for the latest answers.
#pragma once
#include "FaceTracker.h"
#include <atomic>
#include <condition_variable>
#include <mutex>
#include <thread>

namespace rrsense
{
struct Picture
{
	std::vector<unsigned char> Bgra;
	int W = 0, H = 0;
	unsigned long long Number = 0;
	double Time = 0;
};

struct Health
{
	float CameraFps = 0;       // pictures a second that really arrive
	float ProcessMs = 0;       // time to understand one picture
	float DelayMs = 0;         // from the picture arriving to the answer being ready
	int Width = 0, Height = 0;
	bool MicMuted = false;     // muted in Windows itself
	std::string CameraName, Error;
};

class SenseEngine
{
public:
	SenseEngine() = default;
	~SenseEngine();
	bool Start(const FaceTracker::Path& RuntimeLibrary, const FaceTracker::Path& Detector, const FaceTracker::Path& Landmarks, int CameraIndex = 0);
	void Stop();

	Signals GetSignals();
	Health GetHealth();
	void BeginRule(Rule R, float Grace);
	void EndRule();
	RuleState GetRuleState();
	void ResetCounters();
	void ResetPlayer();
	bool TakePicture(Picture& Out);   // false when there is nothing newer than Out.Number

	// Called by the camera and microphone threads.
	void PushPicture(const unsigned char* Data, int W, int H, int Stride);
	void PushSound(float Db, float Seconds);
	static double Now();

private:
	void CameraLoop(int Index);
	void SoundLoop();
	void ThinkLoop();
	void SetError(const std::string& Text);

	std::atomic<bool> Running{false};
	std::thread CameraThread, SoundThread, ThinkThread;
	std::mutex PictureLock, StateLock;
	std::condition_variable PictureReady;
	Picture Latest;
	SignalTracker Tracker;
	RuleWatch Watch;
	Health Stats;
	FaceTracker Face;
};
}
