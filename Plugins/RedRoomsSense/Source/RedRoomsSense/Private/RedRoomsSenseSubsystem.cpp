#include "RedRoomsSenseSubsystem.h"

#include "Engine/Texture2D.h"
#include "Interfaces/IPluginManager.h"
#include "Misc/Paths.h"
#include "RHITypes.h"
#include "SenseEngine.h"

struct URedRoomsSenseSubsystem::FNative
{
	rrsense::SenseEngine Engine;
	rrsense::Picture Picture;
};

void URedRoomsSenseSubsystem::Deinitialize()
{
	StopSense();
	Super::Deinitialize();
}

bool URedRoomsSenseSubsystem::StartSense(int32 CameraIndex)
{
	if (Native.IsValid()) return true;
	const TSharedPtr<IPlugin> Plugin = IPluginManager::Get().FindPlugin(TEXT("RedRoomsSense"));
	if (!Plugin.IsValid()) return false;
	const FString Base = FPaths::ConvertRelativePathToFull(Plugin->GetBaseDir());
	auto File = [&Base](const TCHAR* Name)
	{
		FString Full = Base / Name;
		FPaths::MakePlatformFilename(Full);
		return std::wstring(*Full);
	};
	Native = MakeShared<FNative>();
	if (!Native->Engine.Start(File(TEXT("ThirdParty/onnxruntime/win-x64/rrsense_onnxruntime.dll")),
		File(TEXT("Models/face_detector.onnx")), File(TEXT("Models/face_landmarks.onnx")), CameraIndex))
	{
		State = FRedRoomsSenseState();
		State.Error = UTF8_TO_TCHAR(Native->Engine.GetHealth().Error.c_str());
		UE_LOG(LogTemp, Error, TEXT("RedRoomsSense: %s"), *State.Error);
		Native.Reset();
		return false;
	}
	TickHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &URedRoomsSenseSubsystem::Tick));
	return true;
}

void URedRoomsSenseSubsystem::StopSense()
{
	if (TickHandle.IsValid()) FTSTicker::GetCoreTicker().RemoveTicker(TickHandle);
	TickHandle.Reset();
	Native.Reset();   // closes the camera and waits for its threads
	State = FRedRoomsSenseState();
	CurrentRule = ERedRoomsRule::None;
	RuleState = ERedRoomsRuleState::Idle;
}

void URedRoomsSenseSubsystem::BeginRule(ERedRoomsRule Rule, float GraceSeconds)
{
	CurrentRule = Rule;
	// without the sensor the rule must be played with the buttons
	RuleState = Native.IsValid() ? ERedRoomsRuleState::Grace : ERedRoomsRuleState::NoDevice;
	if (Native.IsValid()) Native->Engine.BeginRule(static_cast<rrsense::Rule>(Rule), GraceSeconds);
}

void URedRoomsSenseSubsystem::EndRule()
{
	CurrentRule = ERedRoomsRule::None;
	RuleState = ERedRoomsRuleState::Idle;
	if (Native.IsValid()) Native->Engine.EndRule();
}

void URedRoomsSenseSubsystem::ResetCounters()
{
	if (Native.IsValid()) Native->Engine.ResetCounters();
	State.Blinks = State.Phrases = State.Jumps = 0;
}

void URedRoomsSenseSubsystem::ResetPlayer()
{
	if (Native.IsValid()) Native->Engine.ResetPlayer();
}

bool URedRoomsSenseSubsystem::Tick(float)
{
	// A Blueprint event below may call StopSense, so the sensor is kept alive until this function ends.
	const TSharedPtr<FNative> Keep = Native;
	if (!Keep.IsValid()) return false;

	const rrsense::Signals S = Keep->Engine.GetSignals();
	const rrsense::Health H = Keep->Engine.GetHealth();
	const ERedRoomsRuleState NewRule = static_cast<ERedRoomsRuleState>(Keep->Engine.GetRuleState());
	const int32 NewBlinks = S.Blinks - State.Blinks;

	State.bCameraOk = S.CameraOk;
	State.bMicOk = S.MicOk;
	State.bMicMutedInWindows = H.MicMuted;
	State.bFaceVisible = S.FaceVisible;
	State.bEyesClosed = S.EyesClosed;
	State.bMoving = S.Moving;
	State.bSpeaking = S.Speaking;
	State.Blinks = S.Blinks;
	State.Phrases = S.Phrases;
	State.Jumps = S.Jumps;
	State.EyeOpenness = S.EyeOpenness;
	State.MoveAmount = S.MoveAmount;
	State.SoundDb = S.SoundDb;
	State.CameraFps = H.CameraFps;
	State.DelayMs = H.DelayMs;
	State.CameraName = UTF8_TO_TCHAR(H.CameraName.c_str());
	State.Error = UTF8_TO_TCHAR(H.Error.c_str());
	UpdateTexture();

	const bool bJustBroken = NewRule == ERedRoomsRuleState::Broken && RuleState != ERedRoomsRuleState::Broken;
	RuleState = NewRule;
	for (int32 Index = 0; Index < NewBlinks; ++Index) OnBlink.Broadcast();
	if (bJustBroken) OnRuleBroken.Broadcast(CurrentRule);
	return Native.IsValid();
}

void URedRoomsSenseSubsystem::UpdateTexture()
{
	if (!Native.IsValid() || !Native->Engine.TakePicture(Native->Picture)) return;
	const rrsense::Picture& Pic = Native->Picture;
	if (!CameraTexture || CameraTexture->GetSizeX() != Pic.W || CameraTexture->GetSizeY() != Pic.H)
	{
		CameraTexture = UTexture2D::CreateTransient(Pic.W, Pic.H, PF_B8G8R8A8);
		if (!CameraTexture) return;
		CameraTexture->SRGB = true;
		CameraTexture->UpdateResource();
	}
	// the copy is handed to the render thread, which frees it when it is done; the game never waits
	const SIZE_T Bytes = SIZE_T(Pic.W) * Pic.H * 4;
	uint8* Copy = static_cast<uint8*>(FMemory::Malloc(Bytes));
	FMemory::Memcpy(Copy, Pic.Bgra.data(), Bytes);
	for (SIZE_T Index = 3; Index < Bytes; Index += 4) Copy[Index] = 255;   // cameras leave the alpha empty
	FUpdateTextureRegion2D* Region = new FUpdateTextureRegion2D(0, 0, 0, 0, Pic.W, Pic.H);
	CameraTexture->UpdateTextureRegions(0, 1, Region, Pic.W * 4, 4, Copy, [](uint8* Data, const FUpdateTextureRegion2D* Regions)
	{
		FMemory::Free(Data);
		delete Regions;
	});
}
