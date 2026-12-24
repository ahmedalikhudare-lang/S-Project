using System.IO;
using UnrealBuildTool;

public class RedRoomsSense : ModuleRules
{
	public RedRoomsSense(ReadOnlyTargetRules Target) : base(Target)
	{
		// The Core folder is plain C++ that includes windows.h, so files are compiled one by one.
		PCHUsage = PCHUsageMode.NoPCHs;
		bUseUnity = false;
		CppStandard = CppStandardVersion.Cpp20;

		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
		PrivateDependencyModuleNames.AddRange(new[] { "Projects", "RHI", "RenderCore" });
		PrivateIncludePaths.Add(Path.Combine(ModuleDirectory, "Private", "Core"));
		PublicSystemIncludePaths.Add(Path.Combine(PluginDirectory, "ThirdParty", "onnxruntime", "include"));
		PublicSystemLibraries.AddRange(new[] { "mf.lib", "mfplat.lib", "mfreadwrite.lib", "mfuuid.lib", "ole32.lib", "strmiids.lib", "ksuser.lib", "uuid.lib" });

		RuntimeDependencies.Add("$(PluginDir)/ThirdParty/onnxruntime/win-x64/rrsense_onnxruntime.dll", StagedFileType.NonUFS);
		RuntimeDependencies.Add("$(PluginDir)/Models/face_detector.onnx", StagedFileType.NonUFS);
		RuntimeDependencies.Add("$(PluginDir)/Models/face_landmarks.onnx", StagedFileType.NonUFS);
	}
}
