#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "RedRoomsSenseSubsystem.generated.h"

class UTexture2D;

UENUM(BlueprintType)
enum class ERedRoomsRule : uint8 { None, Father, Mother, Child };

UENUM(BlueprintType)
enum class ERedRoomsRuleState : uint8
{
	Idle,
	Grace,      // the sign started, the player still has time to react
	Watching,   // the player is obeying
	Broken,     // the player broke the rule
	NoDevice    // the camera stopped: use the buttons instead
};

USTRUCT(BlueprintType)
struct FRedRoomsSenseState
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") bool bCameraOk = false;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") bool bMicOk = false;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") bool bMicMutedInWindows = false;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") bool bFaceVisible = false;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") bool bEyesClosed = false;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") bool bMoving = false;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") bool bSpeaking = false;
	/** Counted since ResetCounters. */
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") int32 Blinks = 0;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") int32 Phrases = 0;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") int32 Jumps = 0;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") float EyeOpenness = 1.f;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") float MoveAmount = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") float SoundDb = -90.f;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") float CameraFps = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") float DelayMs = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") FString CameraName;
	UPROPERTY(BlueprintReadOnly, Category = "RED ROOMS") FString Error;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FRedRoomsBlink);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FRedRoomsRuleBroken, ERedRoomsRule, Rule);

/** The player's real camera and microphone. In a Blueprint: Get RedRoomsSenseSubsystem. */
UCLASS()
class REDROOMSSENSE_API URedRoomsSenseSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Deinitialize() override;

	/** Opens the camera and microphone. Call it after the player agreed. Returns false when the files are missing (see Error). */
	UFUNCTION(BlueprintCallable, Category = "RED ROOMS") bool StartSense(int32 CameraIndex = 0);
	UFUNCTION(BlueprintCallable, Category = "RED ROOMS") void StopSense();

	UFUNCTION(BlueprintPure, Category = "RED ROOMS") FRedRoomsSenseState GetState() const { return State; }
	/** The live camera picture, for the monitor in the room (CAM 00). Empty until the first picture. */
	UFUNCTION(BlueprintPure, Category = "RED ROOMS") UTexture2D* GetCameraTexture() const { return CameraTexture; }

	/** Starts watching a rule when the doll's sign starts. GraceSeconds is the time to react. */
	UFUNCTION(BlueprintCallable, Category = "RED ROOMS") void BeginRule(ERedRoomsRule Rule, float GraceSeconds = 1.5f);
	UFUNCTION(BlueprintCallable, Category = "RED ROOMS") void EndRule();
	UFUNCTION(BlueprintPure, Category = "RED ROOMS") ERedRoomsRuleState GetRuleState() const { return RuleState; }

	/** Call when an order starts, then watch Phrases (count), Jumps (jump) or Phrases again (cry). */
	UFUNCTION(BlueprintCallable, Category = "RED ROOMS") void ResetCounters();
	/** Forgets the learned open-eye size. Call when another person sits down. */
	UFUNCTION(BlueprintCallable, Category = "RED ROOMS") void ResetPlayer();

	UPROPERTY(BlueprintAssignable, Category = "RED ROOMS") FRedRoomsBlink OnBlink;
	UPROPERTY(BlueprintAssignable, Category = "RED ROOMS") FRedRoomsRuleBroken OnRuleBroken;

private:
	bool Tick(float DeltaTime);
	void UpdateTexture();

	UPROPERTY(Transient) TObjectPtr<UTexture2D> CameraTexture;
	FRedRoomsSenseState State;
	ERedRoomsRule CurrentRule = ERedRoomsRule::None;
	ERedRoomsRuleState RuleState = ERedRoomsRuleState::Idle;
	FTSTicker::FDelegateHandle TickHandle;

	struct FNative;
	TSharedPtr<FNative> Native;
};
