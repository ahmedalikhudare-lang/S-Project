#!/bin/sh
# Builds CameraCheck.exe on Linux with mingw. Run from the repository root.
P=Plugins/RedRoomsSense
x86_64-w64-mingw32-g++-posix -std=c++17 -O2 -s -municode -static -w -D_Frees_ptr_opt_= -D_stdcall=__stdcall \
  -I$P/Source/RedRoomsSense/Private/Core -isystem $P/ThirdParty/onnxruntime/include \
  Tools/SenseTest/camera_check.cpp $P/Source/RedRoomsSense/Private/Core/*.cpp -o Tools/SenseTest/CameraCheck.exe \
  -lmf -lmfplat -lmfreadwrite -lmfuuid -lole32 -lstrmiids -lksuser -luuid
