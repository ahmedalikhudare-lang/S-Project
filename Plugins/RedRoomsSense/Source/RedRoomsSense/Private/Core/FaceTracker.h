// Finds the face and its 478 points with two small models run by ONNX Runtime on the CPU.
#pragma once
#include "SenseLogic.h"
#include <memory>
#include <string>

namespace rrsense
{
class FaceTracker
{
public:
	FaceTracker();
	~FaceTracker();
#ifdef _WIN32
	using Path = std::wstring;
#else
	using Path = std::string;
#endif
	bool Load(const Path& RuntimeLibrary, const Path& DetectorModel, const Path& LandmarkModel, std::string& Error);
	FaceReading Process(const unsigned char* Bgra, int W, int H, int Stride);
	const std::vector<float>& Points() const;   // x,y pairs in picture pixels, empty when there is no face
private:
	struct Impl;
	std::unique_ptr<Impl> M;
};
}
