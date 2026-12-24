// Shows what the sensor really gets from this PC, without opening Unreal.
#include "SenseEngine.h"
#include <windows.h>
#include <cstdio>

int wmain()
{
	wchar_t Self[MAX_PATH];
	GetModuleFileNameW(nullptr, Self, MAX_PATH);
	std::wstring Root(Self);
	Root = Root.substr(0, Root.find_last_of(L"\\/")) + L"\\..\\..\\Plugins\\RedRoomsSense\\";
	rrsense::SenseEngine Engine;
	if (!Engine.Start(Root + L"ThirdParty\\onnxruntime\\win-x64\\rrsense_onnxruntime.dll", Root + L"Models\\face_detector.onnx", Root + L"Models\\face_landmarks.onnx"))
	{
		std::printf("ERROR: %s\n", Engine.GetHealth().Error.c_str());
		std::getchar();
		return 1;
	}
	std::printf("Runs for 60 seconds. Blink, close your eyes, hide, move, talk.\n\n");
	for (int I = 0; I < 240; ++I)
	{
		Sleep(250);
		const rrsense::Signals S = Engine.GetSignals();
		const rrsense::Health H = Engine.GetHealth();
		if (I % 20 == 0) std::printf("camera: %s %dx%d %s %s\n", H.CameraName.c_str(), H.Width, H.Height, H.Error.c_str(), H.MicMuted ? "| MIC IS MUTED IN WINDOWS" : "");
		std::printf("fps %4.1f  think %4.1f ms  delay %4.1f ms | face %d  eyes %s (%.2f)  move %d (%.2f)  voice %d (%3.0f dB) | blinks %d phrases %d jumps %d\n",
			H.CameraFps, H.ProcessMs, H.DelayMs, S.FaceVisible, S.EyesClosed ? "SHUT" : "open", S.EyeOpenness, S.Moving, S.MoveAmount, S.Speaking, S.SoundDb, S.Blinks, S.Phrases, S.Jumps);
	}
	Engine.Stop();
	return 0;
}
