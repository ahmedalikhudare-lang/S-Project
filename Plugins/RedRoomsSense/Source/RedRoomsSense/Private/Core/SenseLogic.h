// Turns raw readings (face points, picture motion, sound level) into the answers the game rules need.
// Plain C++ with no Unreal and no Windows in it, so it can be tested on its own (Tools/SenseTest).
#pragma once
#include <algorithm>
#include <cmath>
#include <vector>

namespace rrsense
{
struct Tuning
{
	float ClosedRatio = 0.62f;     // eyes count as closed under this share of the player's own open-eye value
	float OpenRatio = 0.74f;       // and as open again above this one (the gap stops flicker)
	float BlinkMax = 0.6f;         // closed for longer than this is "shutting the eyes", not a blink (seconds)
	float FaceLostAfter = 0.20f;   // the face must be gone this long before the player counts as hidden
	float FaceMoveSpeed = 0.55f;   // face movement that counts as moving, in face widths per second
	float PictureMove = 5.0f;      // whole-picture change that counts as moving (0-255 scale)
	float VoiceOverFloorDb = 14.f; // how far above the room's own noise a sound must be
	float VoiceMinDb = -48.f;      // and never quieter than this
	float PhraseGap = 0.35f;       // silence that ends a phrase (seconds)
	float PhraseMin = 0.15f;       // shorter sounds are clicks, not phrases
	float JumpRise = 0.22f;        // how far the face must rise for a jump, in face heights
};

struct FaceReading
{
	bool Found = false;
	float EyeOpen = 0;             // eye height divided by eye width, average of both eyes
	float X = 0, Y = 0;            // face centre, 0-1 of the picture
	float W = 0, H = 0;            // face size, 0-1 of the picture
};

struct Signals
{
	bool CameraOk = false, MicOk = false;
	bool FaceVisible = false, EyesClosed = false, Moving = false, Speaking = false;
	int Blinks = 0, Phrases = 0, Jumps = 0;
	float EyeOpenness = 1;         // 1 = the player's normal open eyes
	float MoveAmount = 0;          // 1 = the limit
	float SoundDb = -90;
};

class SignalTracker
{
public:
	Tuning T;
	Signals S;

	// One camera picture. PictureMotion comes from MotionMeter.
	void OnFrame(double Now, const FaceReading& F, float PictureMotion)
	{
		const float Dt = LastFrame > 0 ? float(std::clamp(Now - LastFrame, 0.005, 0.25)) : 0.033f;
		LastFrame = Now;

		float Speed = 0;
		if (F.Found)
		{
			if (HadFace)
			{
				// smoothed, so the small shake of the tracker is not read as movement
				const float K = 1 - std::exp(-Dt / 0.06f);
				const float NX = SX + (F.X - SX) * K, NY = SY + (F.Y - SY) * K;
				const float DX = (NX - SX) / std::max(F.W, 0.02f), DY = (NY - SY) / std::max(F.H, 0.02f);
				Speed = std::sqrt(DX * DX + DY * DY) / Dt;
				SX = NX; SY = NY;
			}
			else { SX = F.X; SY = F.Y; }
			LastSeen = Now;
			S.FaceVisible = true;
			UpdateEyes(Now, Dt, F.EyeOpen);
			UpdateJump(Dt, F);
		}
		else if (Now - LastSeen > T.FaceLostAfter)
		{
			S.FaceVisible = false;
			S.EyesClosed = false;
			ClosedSince = -1;
		}
		HadFace = F.Found;

		S.MoveAmount = std::max(Speed / T.FaceMoveSpeed, PictureMotion / T.PictureMove);
		MoveFrames = S.MoveAmount >= 1 ? MoveFrames + 1 : 0;
		S.Moving = MoveFrames >= 2;   // two pictures in a row, so one noisy picture never kills the player
		S.CameraOk = true;
	}

	// One block of sound, as its loudness in dB (0 = loudest).
	void OnSound(double Now, float Db, float Seconds)
	{
		S.MicOk = true;
		LastSound = Now;
		S.SoundDb = Db;
		if (!FloorSet) { Floor = std::min(Db, -40.f); FloorSet = true; }
		// the room noise follows quiet quickly and loud slowly
		const float Rate = Db < Floor ? 4.f : (Speaking ? 0.05f : 0.5f);
		Floor += (Db - Floor) * std::min(1.f, Rate * Seconds);
		const bool Loud = Db > std::max(Floor + T.VoiceOverFloorDb, T.VoiceMinDb);
		if (Loud)
		{
			if (!Speaking) { Speaking = true; LoudFor = 0; }
			LoudFor += Seconds;
			QuietFor = 0;
		}
		else if (Speaking)
		{
			QuietFor += Seconds;
			if (QuietFor >= T.PhraseGap)
			{
				if (LoudFor >= T.PhraseMin) ++S.Phrases;
				Speaking = false;
			}
		}
		S.Speaking = Speaking && QuietFor < 0.1f && LoudFor >= 0.04f;
	}

	// Call often. A device that went quiet is reported as not working instead of as a calm player.
	void Tick(double Now)
	{
		if (Now - LastFrame > 1.0)
		{
			S.CameraOk = S.FaceVisible = S.EyesClosed = S.Moving = false;
			HadFace = false;
			ClosedSince = -1;
		}
		if (Now - LastSound > 1.0) S.MicOk = S.Speaking = false;
	}

	void ResetCounters() { S.Blinks = S.Phrases = S.Jumps = 0; }
	void ResetPlayer() { Baseline = 0; Samples.clear(); }

private:
	void UpdateEyes(double Now, float Dt, float Open)
	{
		// learns this player's open eyes: the 80th percentile of the last readings
		Samples.push_back(Open);
		if (Samples.size() > 150) Samples.erase(Samples.begin());
		if (!S.EyesClosed || Baseline <= 0)
		{
			std::vector<float> Sorted(Samples);
			const size_t N = size_t(float(Sorted.size() - 1) * 0.8f);
			std::nth_element(Sorted.begin(), Sorted.begin() + long(N), Sorted.end());
			const float Target = std::max(Sorted[N], 0.12f);
			Baseline = Baseline <= 0 ? Target : Baseline + (Target - Baseline) * std::min(1.f, Dt * 2);
		}
		S.EyeOpenness = Open / Baseline;
		if (!S.EyesClosed && S.EyeOpenness < T.ClosedRatio)
		{
			S.EyesClosed = true;
			ClosedSince = Now;
		}
		else if (S.EyesClosed && S.EyeOpenness > T.OpenRatio)
		{
			S.EyesClosed = false;
			if (ClosedSince >= 0 && Now - ClosedSince <= T.BlinkMax) ++S.Blinks;
			ClosedSince = -1;
		}
	}

	void UpdateJump(float Dt, const FaceReading& F)
	{
		if (RestY < 0) RestY = F.Y;
		const float Rise = (RestY - F.Y) / std::max(F.H, 0.05f);   // up is a smaller Y
		if (!InAir && Rise > T.JumpRise) InAir = true;
		else if (InAir && Rise < T.JumpRise * 0.4f) { InAir = false; ++S.Jumps; }
		// the resting height drifts slowly, so sitting differently is not a jump
		RestY += (F.Y - RestY) * std::min(1.f, Dt * (InAir ? 0.15f : 0.8f));
	}

	double LastFrame = -10, LastSeen = -10, LastSound = -10, ClosedSince = -1;
	bool HadFace = false, Speaking = false, FloorSet = false, InAir = false;
	int MoveFrames = 0;
	float SX = 0, SY = 0, RestY = -1, Baseline = 0, Floor = -60, LoudFor = 0, QuietFor = 0;
	std::vector<float> Samples;
};

// Change between two pictures on a small grey copy. A change of light over the whole picture
// (the game's own red light on the player's face) is taken out first.
class MotionMeter
{
public:
	static constexpr int W = 64, H = 48;
	float Update(const unsigned char* Bgra, int SrcW, int SrcH, int Stride)
	{
		std::vector<float> Now(size_t(W * H));
		float Mean = 0;
		for (int Y = 0; Y < H; ++Y)
			for (int X = 0; X < W; ++X)
			{
				const int X0 = X * SrcW / W, X1 = std::max(X0 + 1, (X + 1) * SrcW / W);
				const int Y0 = Y * SrcH / H, Y1 = std::max(Y0 + 1, (Y + 1) * SrcH / H);
				int Sum = 0, N = 0;
				for (int J = Y0; J < Y1; J += 2)
					for (int I = X0; I < X1; I += 2)
					{
						const unsigned char* P = Bgra + size_t(J) * size_t(Stride) + size_t(I) * 4;
						Sum += (P[0] * 29 + P[1] * 150 + P[2] * 77) >> 8;
						++N;
					}
				Mean += Now[size_t(Y * W + X)] = float(Sum) / float(N);
			}
		Mean = std::max(Mean / float(W * H), 1.f);
		for (float& V : Now) V *= 110.f / Mean;
		float Diff = 0;
		if (Prev.size() == Now.size())
		{
			for (size_t I = 0; I < Now.size(); ++I) Diff += std::max(0.f, std::fabs(Now[I] - Prev[I]) - 2.f);
			Diff /= float(Now.size());
		}
		Prev.swap(Now);
		return Diff;
	}
private:
	std::vector<float> Prev;
};

enum class Rule { None, Father, Mother, Child };
enum class RuleState { Idle, Grace, Watching, Broken, NoDevice };

// Watches one rule. Grace is the time the player gets to react after the sign starts.
class RuleWatch
{
public:
	float Hold = 0.12f;   // the rule must stay broken this long, so a single bad reading is forgiven
	Rule Current = Rule::None;
	RuleState State = RuleState::Idle;

	void Begin(Rule R, double Now, float Grace)
	{
		Current = R; Start = Now; GraceFor = Grace; BadSince = -1;
		State = R == Rule::None ? RuleState::Idle : RuleState::Grace;
	}
	void End() { Current = Rule::None; State = RuleState::Idle; }

	RuleState Update(double Now, const Signals& S)
	{
		if (Current == Rule::None || State == RuleState::Broken) return State;
		if (Now - Start < GraceFor) return State = RuleState::Grace;
		// a camera that stopped never kills the player: the game must fall back to the buttons
		if (!S.CameraOk) { BadSince = -1; return State = RuleState::NoDevice; }
		State = RuleState::Watching;
		bool Bad = false;
		if (Current == Rule::Father) Bad = S.Moving || S.Speaking;
		if (Current == Rule::Mother) Bad = S.FaceVisible;
		if (Current == Rule::Child) Bad = S.FaceVisible && !S.EyesClosed;   // hands over the face count as closed
		if (!Bad) BadSince = -1;
		else if (BadSince < 0) BadSince = Now;
		else if (Now - BadSince >= Hold) State = RuleState::Broken;
		return State;
	}
private:
	double Start = 0, BadSince = -1;
	float GraceFor = 0;
};
}
