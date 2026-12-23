// The Windows side: the camera through Media Foundation and the microphone through WASAPI.
#include "SenseEngine.h"
#include <chrono>
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <initguid.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <mferror.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <endpointvolume.h>
#include <ks.h>
#include <ksproxy.h>
#include <ksmedia.h>

namespace rrsense
{
namespace
{
template <class T> struct Com
{
	T* P = nullptr;
	Com() = default;
	Com(const Com&) = delete;
	Com& operator=(const Com&) = delete;
	~Com() { Reset(); }
	void Reset() { if (P) { P->Release(); P = nullptr; } }
	T** Out() { Reset(); return &P; }
	void** Void() { return reinterpret_cast<void**>(Out()); }
	T* operator->() const { return P; }
	explicit operator bool() const { return P != nullptr; }
};

std::string Utf8(const wchar_t* W)
{
	const int N = WideCharToMultiByte(CP_UTF8, 0, W, -1, nullptr, 0, nullptr, nullptr);
	std::string R(size_t(std::max(N, 1)), '\0');
	WideCharToMultiByte(CP_UTF8, 0, W, -1, &R[0], N, nullptr, nullptr);
	R.resize(R.size() - 1);
	return R;
}

// In a dark room a webcam quietly drops to 5-15 pictures a second to collect more light.
// This tells it to keep its speed and accept a darker picture. Cameras without the option ignore it.
void KeepSpeedInTheDark(IMFMediaSource* Source)
{
	Com<IKsControl> Control;
	if (FAILED(Source->QueryInterface(IID_IKsControl, Control.Void()))) return;
	KSPROPERTY_CAMERACONTROL_S Prop = {};
	Prop.Property.Set = PROPSETID_VIDCAP_CAMERACONTROL;
	Prop.Property.Id = 19;   // KSPROPERTY_CAMERACONTROL_AUTO_EXPOSURE_PRIORITY
	Prop.Property.Flags = KSPROPERTY_TYPE_SET;
	Prop.Value = 0;
	Prop.Flags = KSPROPERTY_CAMERACONTROL_FLAGS_MANUAL;
	ULONG Bytes = 0;
	Control->KsProperty(reinterpret_cast<PKSPROPERTY>(&Prop), sizeof(Prop), &Prop, sizeof(Prop), &Bytes);
}

// Picks the camera's own mode: 30 a second or more first, then the size closest to 640x480.
bool PickMode(IMFSourceReader* Reader)
{
	Com<IMFMediaType> Best;
	double BestScore = -1e9;
	for (DWORD I = 0;; ++I)
	{
		Com<IMFMediaType> Type;
		if (FAILED(Reader->GetNativeMediaType(DWORD(MF_SOURCE_READER_FIRST_VIDEO_STREAM), I, Type.Out()))) break;
		UINT32 W = 0, H = 0, Num = 0, Den = 1;
		MFGetAttributeSize(Type.P, MF_MT_FRAME_SIZE, &W, &H);
		MFGetAttributeRatio(Type.P, MF_MT_FRAME_RATE, &Num, &Den);
		if (!W || !H || !Den) continue;
		const double Fps = double(Num) / Den;
		double Score = std::min(Fps, 30.0) * 100 + (Fps > 31 ? -5 : 0);
		Score -= std::abs(double(W) - 640) / 4 + std::abs(double(H) - 480) / 4 + (H < 360 ? 400 : 0);
		if (Score > BestScore)
		{
			BestScore = Score;
			std::swap(Best.P, Type.P);
		}
	}
	return Best && SUCCEEDED(Reader->SetCurrentMediaType(DWORD(MF_SOURCE_READER_FIRST_VIDEO_STREAM), nullptr, Best.P));
}
}

void SenseEngine::CameraLoop(int Index)
{
	const HRESULT Init = CoInitializeEx(nullptr, COINIT_MULTITHREADED);
	MFStartup(MF_VERSION, MFSTARTUP_LITE);
	const DWORD Stream = DWORD(MF_SOURCE_READER_FIRST_VIDEO_STREAM);

	// opens the camera, and opens it again if it is unplugged or taken by another program
	while (Running)
	{
		std::string Problem;
		{
			Com<IMFAttributes> Want;
			IMFActivate** Devices = nullptr;
			UINT32 Count = 0;
			MFCreateAttributes(Want.Out(), 1);
			if (Want) Want->SetGUID(MF_DEVSOURCE_ATTRIBUTE_SOURCE_TYPE, MF_DEVSOURCE_ATTRIBUTE_SOURCE_TYPE_VIDCAP_GUID);
			if (Want) MFEnumDeviceSources(Want.P, &Devices, &Count);
			Com<IMFMediaSource> Source;
			if (Count == 0) Problem = "No camera found";
			else
			{
				IMFActivate* Device = Devices[std::min(UINT32(std::max(Index, 0)), Count - 1)];
				WCHAR* Name = nullptr;
				UINT32 Length = 0;
				if (SUCCEEDED(Device->GetAllocatedString(MF_DEVSOURCE_ATTRIBUTE_FRIENDLY_NAME, &Name, &Length)))
				{
					std::lock_guard<std::mutex> Guard(StateLock);
					Stats.CameraName = Utf8(Name);
					CoTaskMemFree(Name);
				}
				if (FAILED(Device->ActivateObject(IID_IMFMediaSource, Source.Void()))) Problem = "The camera could not be opened";
			}
			for (UINT32 I = 0; I < Count; ++I) Devices[I]->Release();
			CoTaskMemFree(Devices);

			Com<IMFAttributes> Options;
			Com<IMFSourceReader> Reader;
			if (Source)
			{
				KeepSpeedInTheDark(Source.P);
				MFCreateAttributes(Options.Out(), 2);
				if (Options)
				{
					Options->SetUINT32(MF_SOURCE_READER_ENABLE_VIDEO_PROCESSING, TRUE);
					Options->SetUINT32(MF_LOW_LATENCY, TRUE);
				}
				Com<IMFMediaType> Rgb;
				MFCreateMediaType(Rgb.Out());
				if (SUCCEEDED(MFCreateSourceReaderFromMediaSource(Source.P, Options.P, Reader.Out())) && Rgb)
				{
					PickMode(Reader.P);
					Rgb->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video);
					Rgb->SetGUID(MF_MT_SUBTYPE, MFVideoFormat_RGB32);
					if (FAILED(Reader->SetCurrentMediaType(Stream, nullptr, Rgb.P))) { Reader.Reset(); Problem = "The camera's picture format is not supported"; }
				}
				else Problem = "The camera could not be read";
			}

			UINT32 W = 0, H = 0;
			LONG Stride = 0;
			bool NeedType = true, Cleared = false;
			while (Running && Reader)
			{
				DWORD Flags = 0;
				Com<IMFSample> Sample;
				const HRESULT Read = Reader->ReadSample(Stream, 0, nullptr, &Flags, nullptr, Sample.Out());
				if (FAILED(Read) || (Flags & (MF_SOURCE_READERF_ERROR | MF_SOURCE_READERF_ENDOFSTREAM)))
				{
					Problem = Read == HRESULT(0x80070005L) ? "Windows blocks the camera: allow it in Settings > Privacy > Camera" : "The camera stopped. Another program may be using it";
					break;
				}
				if (NeedType || (Flags & MF_SOURCE_READERF_CURRENTMEDIATYPECHANGED))
				{
					Com<IMFMediaType> Type;
					if (FAILED(Reader->GetCurrentMediaType(Stream, Type.Out()))) break;
					MFGetAttributeSize(Type.P, MF_MT_FRAME_SIZE, &W, &H);
					UINT32 Raw = 0;
					Stride = SUCCEEDED(Type->GetUINT32(MF_MT_DEFAULT_STRIDE, &Raw)) ? LONG(INT32(Raw)) : LONG(W * 4);
					NeedType = false;
				}
				if (!Sample || !W || !H) continue;
				Com<IMFMediaBuffer> Buffer;
				if (FAILED(Sample->GetBufferByIndex(0, Buffer.Out()))) continue;
				Com<IMF2DBuffer> Flat;
				BYTE* Data = nullptr;
				LONG Pitch = 0;
				if (SUCCEEDED(Buffer->QueryInterface(IID_IMF2DBuffer, Flat.Void())) && SUCCEEDED(Flat->Lock2D(&Data, &Pitch)))
				{
					PushPicture(Data, int(W), int(H), int(Pitch));
					Flat->Unlock2D();
				}
				else
				{
					DWORD Size = 0;
					if (FAILED(Buffer->Lock(&Data, nullptr, &Size))) continue;
					const LONG Row = Stride < 0 ? -Stride : Stride;
					if (Size >= DWORD(Row) * H) PushPicture(Stride < 0 ? Data + size_t(Row) * (H - 1) : Data, int(W), int(H), int(Stride));
					Buffer->Unlock();
				}
				if (!Cleared) { SetError(""); Cleared = true; }
			}
			Reader.Reset();
			if (Source) Source->Shutdown();
		}
		if (!Problem.empty()) SetError(Problem);
		for (int I = 0; I < 10 && Running; ++I) std::this_thread::sleep_for(std::chrono::milliseconds(100));
	}
	MFShutdown();
	if (SUCCEEDED(Init)) CoUninitialize();
}

void SenseEngine::SoundLoop()
{
	const HRESULT Init = CoInitializeEx(nullptr, COINIT_MULTITHREADED);
	while (Running)
	{
		{
			Com<IMMDeviceEnumerator> List;
			Com<IMMDevice> Device;
			Com<IAudioClient> Client;
			Com<IAudioCaptureClient> Capture;
			Com<IAudioEndpointVolume> Volume;
			WAVEFORMATEX* Format = nullptr;
			bool Good = SUCCEEDED(CoCreateInstance(CLSID_MMDeviceEnumerator, nullptr, CLSCTX_ALL, IID_IMMDeviceEnumerator, List.Void()))
				&& SUCCEEDED(List->GetDefaultAudioEndpoint(eCapture, eConsole, Device.Out()))
				&& SUCCEEDED(Device->Activate(IID_IAudioClient, CLSCTX_ALL, nullptr, Client.Void()))
				&& SUCCEEDED(Client->GetMixFormat(&Format));
			if (Good) Device->Activate(IID_IAudioEndpointVolume, CLSCTX_ALL, nullptr, Volume.Void());
			bool Floats = false;
			if (Good)
			{
				Floats = Format->wFormatTag == WAVE_FORMAT_IEEE_FLOAT;
				if (Format->wFormatTag == WAVE_FORMAT_EXTENSIBLE)
					Floats = IsEqualGUID(reinterpret_cast<WAVEFORMATEXTENSIBLE*>(Format)->SubFormat, KSDATAFORMAT_SUBTYPE_IEEE_FLOAT) != 0;
				Good = (Floats && Format->wBitsPerSample == 32) || Format->wBitsPerSample == 16;
			}
			Good = Good && SUCCEEDED(Client->Initialize(AUDCLNT_SHAREMODE_SHARED, 0, 1000000, 0, Format, nullptr))
				&& SUCCEEDED(Client->GetService(IID_IAudioCaptureClient, Capture.Void())) && SUCCEEDED(Client->Start());

			double Sum = 0, NextMuteCheck = 0;
			unsigned Samples = 0;
			while (Running && Good)
			{
				if (Now() > NextMuteCheck)
				{
					NextMuteCheck = Now() + 1;
					BOOL Muted = FALSE;
					if (Volume) Volume->GetMute(&Muted);
					std::lock_guard<std::mutex> Guard(StateLock);
					Stats.MicMuted = Muted != FALSE;
				}
				UINT32 Waiting = 0;
				if (FAILED(Capture->GetNextPacketSize(&Waiting))) break;
				if (!Waiting) { std::this_thread::sleep_for(std::chrono::milliseconds(5)); continue; }
				BYTE* Data = nullptr;
				UINT32 Frames = 0;
				DWORD Flags = 0;
				if (FAILED(Capture->GetBuffer(&Data, &Frames, &Flags, nullptr, nullptr))) break;
				const unsigned Channels = Format->nChannels, Block = Format->nSamplesPerSec / 50;   // 20 ms
				for (UINT32 I = 0; I < Frames; ++I)
				{
					double V = 0;
					if (!(Flags & AUDCLNT_BUFFERFLAGS_SILENT))
						V = Floats ? double(reinterpret_cast<const float*>(Data)[size_t(I) * Channels]) : reinterpret_cast<const short*>(Data)[size_t(I) * Channels] / 32768.0;
					Sum += V * V;
					if (++Samples >= Block)
					{
						PushSound(float(10 * std::log10(Sum / Samples + 1e-9)), 0.02f);
						Sum = 0; Samples = 0;
					}
				}
				Capture->ReleaseBuffer(Frames);
			}
			if (Client) Client->Stop();
			CoTaskMemFree(Format);
		}
		for (int I = 0; I < 10 && Running; ++I) std::this_thread::sleep_for(std::chrono::milliseconds(100));
	}
	if (SUCCEEDED(Init)) CoUninitialize();
}
}
#else
// Other systems have no devices here; the tests push pictures and sound by hand.
namespace rrsense
{
void SenseEngine::CameraLoop(int) {}
void SenseEngine::SoundLoop() {}
}
#endif
