.class public Lcom/thermalzk/ThermalHook;
.super Ljava/lang/Object;
.source "ThermalHook.java"


# static fields
.field private static final KEY_PERAPP:Ljava/lang/String; = "zk_thermal_perapp"

.field private static final KEY_PROFILES:Ljava/lang/String; = "zk_thermal_profiles"

.field private static final KEY_SCONFIG:Ljava/lang/String; = "zk_thermal_sconfig"

.field private static final PER_APP_APPLY_DELAY_MS:J = 0x1f4L

.field private static final SCONFIG_PATH:Ljava/lang/String; = "/sys/class/thermal/thermal_message/sconfig"

.field private static final TAG:Ljava/lang/String; = "ThermalHook"

.field private static sInstance:Lcom/thermalzk/ThermalHook;


# instance fields
.field private final mContext:Landroid/content/Context;

.field private mCurrentForegroundPkg:Ljava/lang/String;

.field private mGlobalSconfigValue:I

.field private mGlobalZeroApplied:Z

.field private final mHandler:Landroid/os/Handler;

.field private mInitialZeroApplied:Z

.field private mInitialized:Z

.field private mIsCustomApplied:Z

.field private mIsHookEnabled:Z

.field private mIsScreenOn:Z

.field private mPendingPerAppApply:Ljava/lang/Runnable;

.field private mPerAppMode:Z

.field private mSconfigObserver:Landroid/os/FileObserver;

.field private mScreenReceiver:Landroid/content/BroadcastReceiver;

.field private mSettingsObserver:Landroid/database/ContentObserver;

.field private final mThermalConfigMap:Ljava/util/Map;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/Map<",
            "Ljava/lang/String;",
            "Ljava/lang/Integer;",
            ">;"
        }
    .end annotation
.end field


# direct methods
.method static bridge synthetic -$$Nest$fgetmCurrentForegroundPkg(Lcom/thermalzk/ThermalHook;)Ljava/lang/String;
    .registers 1

    iget-object p0, p0, Lcom/thermalzk/ThermalHook;->mCurrentForegroundPkg:Ljava/lang/String;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fgetmGlobalSconfigValue(Lcom/thermalzk/ThermalHook;)I
    .registers 1

    iget p0, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    return p0
.end method

.method static bridge synthetic -$$Nest$fgetmHandler(Lcom/thermalzk/ThermalHook;)Landroid/os/Handler;
    .registers 1

    iget-object p0, p0, Lcom/thermalzk/ThermalHook;->mHandler:Landroid/os/Handler;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fgetmIsHookEnabled(Lcom/thermalzk/ThermalHook;)Z
    .registers 1

    iget-boolean p0, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    return p0
.end method

.method static bridge synthetic -$$Nest$fgetmIsScreenOn(Lcom/thermalzk/ThermalHook;)Z
    .registers 1

    iget-boolean p0, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    return p0
.end method

.method static bridge synthetic -$$Nest$fgetmPerAppMode(Lcom/thermalzk/ThermalHook;)Z
    .registers 1

    iget-boolean p0, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    return p0
.end method

.method static bridge synthetic -$$Nest$fgetmThermalConfigMap(Lcom/thermalzk/ThermalHook;)Ljava/util/Map;
    .registers 1

    iget-object p0, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fputmCurrentForegroundPkg(Lcom/thermalzk/ThermalHook;Ljava/lang/String;)V
    .registers 2

    iput-object p1, p0, Lcom/thermalzk/ThermalHook;->mCurrentForegroundPkg:Ljava/lang/String;

    return-void
.end method

.method static bridge synthetic -$$Nest$fputmPendingPerAppApply(Lcom/thermalzk/ThermalHook;Ljava/lang/Runnable;)V
    .registers 2

    iput-object p1, p0, Lcom/thermalzk/ThermalHook;->mPendingPerAppApply:Ljava/lang/Runnable;

    return-void
.end method

.method static bridge synthetic -$$Nest$mcheckAndApplyPerAppSconfig(Lcom/thermalzk/ThermalHook;Ljava/lang/String;)V
    .registers 2

    invoke-direct {p0, p1}, Lcom/thermalzk/ThermalHook;->checkAndApplyPerAppSconfig(Ljava/lang/String;)V

    return-void
.end method

.method static bridge synthetic -$$Nest$menforceGlobalSconfig(Lcom/thermalzk/ThermalHook;)V
    .registers 1

    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->enforceGlobalSconfig()V

    return-void
.end method

.method static bridge synthetic -$$Nest$mhandleScreenOff(Lcom/thermalzk/ThermalHook;)V
    .registers 1

    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->handleScreenOff()V

    return-void
.end method

.method static bridge synthetic -$$Nest$mhandleScreenOn(Lcom/thermalzk/ThermalHook;)V
    .registers 1

    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->handleScreenOn()V

    return-void
.end method

.method static bridge synthetic -$$Nest$mschedulePerAppSconfigApply(Lcom/thermalzk/ThermalHook;Ljava/lang/String;)V
    .registers 2

    invoke-direct {p0, p1}, Lcom/thermalzk/ThermalHook;->schedulePerAppSconfigApply(Ljava/lang/String;)V

    return-void
.end method

.method static bridge synthetic -$$Nest$mupdateConfig(Lcom/thermalzk/ThermalHook;)V
    .registers 1

    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->updateConfig()V

    return-void
.end method

.method private constructor <init>(Landroid/content/Context;)V
    .registers 4

    .line 70
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    const/4 v0, 0x0

    .line 49
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    const/4 v1, 0x1

    .line 50
    iput-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    .line 54
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    .line 55
    iput v0, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    .line 56
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mGlobalZeroApplied:Z

    .line 57
    new-instance v1, Ljava/util/HashMap;

    invoke-direct {v1}, Ljava/util/HashMap;-><init>()V

    iput-object v1, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    .line 59
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    .line 60
    const-string v0, ""

    iput-object v0, p0, Lcom/thermalzk/ThermalHook;->mCurrentForegroundPkg:Ljava/lang/String;

    .line 71
    iput-object p1, p0, Lcom/thermalzk/ThermalHook;->mContext:Landroid/content/Context;

    .line 72
    new-instance p1, Lcom/thermalzk/ThermalHook$1;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v0

    invoke-direct {p1, p0, v0}, Lcom/thermalzk/ThermalHook$1;-><init>(Lcom/thermalzk/ThermalHook;Landroid/os/Looper;)V

    iput-object p1, p0, Lcom/thermalzk/ThermalHook;->mHandler:Landroid/os/Handler;

    return-void
.end method

.method private applyCurrentMode()V
    .registers 4

    .line 317
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    if-nez v0, :cond_f

    .line 318
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mSconfigObserver:Landroid/os/FileObserver;

    if-eqz v0, :cond_b

    invoke-virtual {v0}, Landroid/os/FileObserver;->stopWatching()V

    .line 319
    :cond_b
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->cancelPendingPerAppApply()V

    return-void

    .line 324
    :cond_f
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    if-nez v0, :cond_14

    goto :goto_35

    .line 326
    :cond_14
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    const/4 v1, 0x0

    if-eqz v0, :cond_3c

    .line 327
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mSconfigObserver:Landroid/os/FileObserver;

    if-eqz v0, :cond_20

    invoke-virtual {v0}, Landroid/os/FileObserver;->stopWatching()V

    .line 329
    :cond_20
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mCurrentForegroundPkg:Ljava/lang/String;

    if-eqz v0, :cond_36

    iget-object v2, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    invoke-interface {v2, v0}, Ljava/util/Map;->containsKey(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_36

    .line 330
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    if-eqz v0, :cond_35

    .line 331
    invoke-static {v1, v1}, Lcom/miui/powerkeeper/utils/ThermalStoreUtils;->comunicateWithNative(IZ)V

    .line 332
    iput-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    :cond_35
    :goto_35
    return-void

    .line 335
    :cond_36
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mCurrentForegroundPkg:Ljava/lang/String;

    invoke-direct {p0, v0}, Lcom/thermalzk/ThermalHook;->schedulePerAppSconfigApply(Ljava/lang/String;)V

    return-void

    .line 338
    :cond_3c
    iput-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    .line 340
    iget v0, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    if-nez v0, :cond_46

    .line 341
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->enterGlobalZeroIdle()V

    return-void

    .line 344
    :cond_46
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mSconfigObserver:Landroid/os/FileObserver;

    if-eqz v0, :cond_4d

    invoke-virtual {v0}, Landroid/os/FileObserver;->startWatching()V

    .line 345
    :cond_4d
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->enforceGlobalSconfig()V

    return-void
.end method

.method private applyInitialZeroOnce()V
    .registers 3

    .line 282
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mInitialZeroApplied:Z

    if-eqz v0, :cond_5

    return-void

    :cond_5
    const/4 v0, 0x0

    .line 284
    invoke-static {v0, v0}, Lcom/miui/powerkeeper/utils/ThermalStoreUtils;->comunicateWithNative(IZ)V

    const/4 v1, 0x1

    .line 285
    iput-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mInitialZeroApplied:Z

    .line 286
    iput-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mGlobalZeroApplied:Z

    .line 287
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    .line 289
    const-string p0, "ThermalHook"

    const-string v0, "Initial thermal reset applied: sconfig=0"

    invoke-static {p0, v0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    return-void
.end method

.method private cancelPendingPerAppApply()V
    .registers 3

    .line 374
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mPendingPerAppApply:Ljava/lang/Runnable;

    if-eqz v0, :cond_c

    .line 375
    iget-object v1, p0, Lcom/thermalzk/ThermalHook;->mHandler:Landroid/os/Handler;

    invoke-virtual {v1, v0}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    const/4 v0, 0x0

    .line 376
    iput-object v0, p0, Lcom/thermalzk/ThermalHook;->mPendingPerAppApply:Ljava/lang/Runnable;

    :cond_c
    return-void
.end method

.method private checkAndApplyPerAppSconfig(Ljava/lang/String;)V
    .registers 4

    .line 381
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    if-eqz v0, :cond_34

    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    if-eqz v0, :cond_34

    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    if-eqz v0, :cond_34

    if-nez p1, :cond_f

    goto :goto_34

    .line 383
    :cond_f
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    invoke-interface {v0, p1}, Ljava/util/Map;->containsKey(Ljava/lang/Object;)Z

    move-result v0

    const/4 v1, 0x0

    if-eqz v0, :cond_2b

    .line 384
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    invoke-interface {v0, p1}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p1

    check-cast p1, Ljava/lang/Integer;

    invoke-virtual {p1}, Ljava/lang/Integer;->intValue()I

    move-result p1

    .line 385
    invoke-static {p1, v1}, Lcom/miui/powerkeeper/utils/ThermalStoreUtils;->comunicateWithNative(IZ)V

    const/4 p1, 0x1

    .line 386
    iput-boolean p1, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    return-void

    .line 388
    :cond_2b
    iget-boolean p1, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    if-eqz p1, :cond_34

    .line 389
    invoke-static {v1, v1}, Lcom/miui/powerkeeper/utils/ThermalStoreUtils;->comunicateWithNative(IZ)V

    .line 390
    iput-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    :cond_34
    :goto_34
    return-void
.end method

.method private disableHook(ZLjava/lang/String;)V
    .registers 5

    .line 297
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->cancelPendingPerAppApply()V

    .line 298
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mSconfigObserver:Landroid/os/FileObserver;

    if-eqz v0, :cond_a

    .line 299
    invoke-virtual {v0}, Landroid/os/FileObserver;->stopWatching()V

    :cond_a
    const/4 v0, 0x0

    .line 302
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    .line 303
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    .line 304
    iput v0, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    .line 305
    iget-object v1, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    invoke-interface {v1}, Ljava/util/Map;->clear()V

    if-eqz p1, :cond_1b

    .line 308
    invoke-static {v0, v0}, Lcom/miui/powerkeeper/utils/ThermalStoreUtils;->comunicateWithNative(IZ)V

    .line 310
    :cond_1b
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    .line 312
    new-instance p0, Ljava/lang/StringBuilder;

    const-string p1, "Thermal hook disabled: "

    invoke-direct {p0, p1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p0, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p0

    invoke-virtual {p0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    const-string p1, "ThermalHook"

    invoke-static {p1, p0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    return-void
.end method

.method private enforceGlobalSconfig()V
    .registers 3

    .line 416
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    if-eqz v0, :cond_22

    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    if-nez v0, :cond_22

    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    if-eqz v0, :cond_22

    iget v0, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    if-nez v0, :cond_11

    goto :goto_22

    .line 418
    :cond_11
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->readCurrentSconfig()I

    move-result v0

    const/4 v1, -0x1

    if-eq v0, v1, :cond_1c

    .line 419
    iget v1, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    if-eq v0, v1, :cond_22

    .line 420
    :cond_1c
    iget p0, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    const/4 v0, 0x0

    invoke-static {p0, v0}, Lcom/miui/powerkeeper/utils/ThermalStoreUtils;->comunicateWithNative(IZ)V

    :cond_22
    :goto_22
    return-void
.end method

.method private enterGlobalZeroIdle()V
    .registers 3

    .line 429
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->cancelPendingPerAppApply()V

    .line 430
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mSconfigObserver:Landroid/os/FileObserver;

    if-eqz v0, :cond_a

    .line 431
    invoke-virtual {v0}, Landroid/os/FileObserver;->stopWatching()V

    :cond_a
    const/4 v0, 0x0

    .line 434
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    .line 435
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    .line 436
    iput v0, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    .line 437
    iget-object v1, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    invoke-interface {v1}, Ljava/util/Map;->clear()V

    .line 439
    iget-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mGlobalZeroApplied:Z

    if-nez v1, :cond_20

    .line 440
    invoke-static {v0, v0}, Lcom/miui/powerkeeper/utils/ThermalStoreUtils;->comunicateWithNative(IZ)V

    const/4 v1, 0x1

    .line 441
    iput-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mGlobalZeroApplied:Z

    .line 444
    :cond_20
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    .line 445
    const-string p0, "ThermalHook"

    const-string v0, "Thermal hook idle: global sconfig is 0"

    invoke-static {p0, v0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    return-void
.end method

.method public static declared-synchronized getInstance(Landroid/content/Context;)Lcom/thermalzk/ThermalHook;
    .registers 3

    const-class v0, Lcom/thermalzk/ThermalHook;

    monitor-enter v0

    .line 64
    :try_start_3
    sget-object v1, Lcom/thermalzk/ThermalHook;->sInstance:Lcom/thermalzk/ThermalHook;

    if-nez v1, :cond_12

    .line 65
    new-instance v1, Lcom/thermalzk/ThermalHook;

    invoke-virtual {p0}, Landroid/content/Context;->getApplicationContext()Landroid/content/Context;

    move-result-object p0

    invoke-direct {v1, p0}, Lcom/thermalzk/ThermalHook;-><init>(Landroid/content/Context;)V

    sput-object v1, Lcom/thermalzk/ThermalHook;->sInstance:Lcom/thermalzk/ThermalHook;
    :try_end_12
    .catchall {:try_start_3 .. :try_end_12} :catchall_14

    .line 67
    :cond_12
    monitor-exit v0

    return-object v1

    :catchall_14
    move-exception p0

    :try_start_15
    monitor-exit v0
    :try_end_16
    .catchall {:try_start_15 .. :try_end_16} :catchall_14

    throw p0
.end method

.method private handleScreenOff()V
    .registers 3

    const/4 v0, 0x0

    .line 155
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    .line 156
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->cancelPendingPerAppApply()V

    .line 157
    iget-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    if-eqz v1, :cond_21

    .line 159
    iget-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    if-nez v1, :cond_15

    iget-object v1, p0, Lcom/thermalzk/ThermalHook;->mSconfigObserver:Landroid/os/FileObserver;

    if-eqz v1, :cond_15

    .line 160
    invoke-virtual {v1}, Landroid/os/FileObserver;->stopWatching()V

    .line 164
    :cond_15
    invoke-static {v0, v0}, Lcom/miui/powerkeeper/utils/ThermalStoreUtils;->comunicateWithNative(IZ)V

    .line 166
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    .line 167
    const-string p0, "ThermalHook"

    const-string v0, "Screen turned OFF. Set sconfig to 0 and paused hook operations."

    invoke-static {p0, v0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    :cond_21
    return-void
.end method

.method private handleScreenOn()V
    .registers 3

    const/4 v0, 0x1

    .line 172
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    .line 173
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    if-eqz v0, :cond_11

    .line 174
    const-string v0, "ThermalHook"

    const-string v1, "Screen turned ON. Restoring previous sconfig state."

    invoke-static {v0, v1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 175
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->applyCurrentMode()V

    :cond_11
    return-void
.end method

.method private readCurrentSconfig()I
    .registers 2

    .line 450
    :try_start_0
    const-string p0, "/sys/class/thermal/thermal_message/sconfig"

    invoke-static {p0}, Lcom/miui/powerkeeper/utils/FileUtil;->getFileString(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p0

    if-eqz p0, :cond_1b

    .line 451
    invoke-virtual {p0}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/String;->isEmpty()Z

    move-result v0

    if-nez v0, :cond_1b

    .line 452
    invoke-virtual {p0}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object p0

    invoke-static {p0}, Ljava/lang/Integer;->parseInt(Ljava/lang/String;)I

    move-result p0
    :try_end_1a
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_1a} :catch_1b

    return p0

    :catch_1b
    :cond_1b
    const/4 p0, -0x1

    return p0
.end method

.method private schedulePerAppSconfigApply(Ljava/lang/String;)V
    .registers 5

    .line 355
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->cancelPendingPerAppApply()V

    .line 356
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    if-eqz v0, :cond_2c

    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    if-eqz v0, :cond_2c

    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    if-eqz v0, :cond_2c

    invoke-static {p1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    if-nez v0, :cond_2c

    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    .line 357
    invoke-interface {v0, p1}, Ljava/util/Map;->containsKey(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_1e

    goto :goto_2c

    .line 361
    :cond_1e
    new-instance v0, Lcom/thermalzk/ThermalHook$4;

    invoke-direct {v0, p0, p1}, Lcom/thermalzk/ThermalHook$4;-><init>(Lcom/thermalzk/ThermalHook;Ljava/lang/String;)V

    iput-object v0, p0, Lcom/thermalzk/ThermalHook;->mPendingPerAppApply:Ljava/lang/Runnable;

    .line 370
    iget-object p0, p0, Lcom/thermalzk/ThermalHook;->mHandler:Landroid/os/Handler;

    const-wide/16 v1, 0x1f4

    invoke-virtual {p0, v0, v1, v2}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    :cond_2c
    :goto_2c
    return-void
.end method

.method private setupFileObserver()V
    .registers 4

    .line 396
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mSconfigObserver:Landroid/os/FileObserver;

    if-nez v0, :cond_13

    .line 397
    new-instance v0, Lcom/thermalzk/ThermalHook$5;

    new-instance v1, Ljava/io/File;

    const-string v2, "/sys/class/thermal/thermal_message/sconfig"

    invoke-direct {v1, v2}, Ljava/io/File;-><init>(Ljava/lang/String;)V

    const/4 v2, 0x2

    invoke-direct {v0, p0, v1, v2}, Lcom/thermalzk/ThermalHook$5;-><init>(Lcom/thermalzk/ThermalHook;Ljava/io/File;I)V

    iput-object v0, p0, Lcom/thermalzk/ThermalHook;->mSconfigObserver:Landroid/os/FileObserver;

    :cond_13
    return-void
.end method

.method private updateConfig()V
    .registers 14

    .line 181
    const-string v0, "ThermalHook"

    :try_start_2
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->cancelPendingPerAppApply()V

    .line 183
    iget-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    .line 184
    iget v2, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    .line 185
    iget-boolean v3, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    .line 187
    iget-object v4, p0, Lcom/thermalzk/ThermalHook;->mContext:Landroid/content/Context;

    .line 188
    invoke-virtual {v4}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v4

    const-string v5, "zk_thermal_perapp"

    .line 187
    invoke-static {v4, v5}, Landroid/provider/Settings$System;->getString(Landroid/content/ContentResolver;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v4

    .line 189
    iget-object v5, p0, Lcom/thermalzk/ThermalHook;->mContext:Landroid/content/Context;

    .line 190
    invoke-virtual {v5}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v5

    const-string v6, "zk_thermal_sconfig"

    .line 189
    invoke-static {v5, v6}, Landroid/provider/Settings$System;->getString(Landroid/content/ContentResolver;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v5

    .line 191
    iget-object v6, p0, Lcom/thermalzk/ThermalHook;->mContext:Landroid/content/Context;

    .line 192
    invoke-virtual {v6}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v6

    const-string v7, "zk_thermal_profiles"

    .line 191
    invoke-static {v6, v7}, Landroid/provider/Settings$System;->getString(Landroid/content/ContentResolver;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v6

    const/4 v7, 0x0

    if-nez v4, :cond_3e

    if-nez v5, :cond_3e

    if-nez v6, :cond_3e

    .line 197
    iput-boolean v7, p0, Lcom/thermalzk/ThermalHook;->mGlobalZeroApplied:Z

    .line 198
    const-string v1, "all thermal settings keys are null"

    invoke-direct {p0, v3, v1}, Lcom/thermalzk/ThermalHook;->disableHook(ZLjava/lang/String;)V

    return-void

    .line 202
    :cond_3e
    const-string v8, "1"

    if-eqz v4, :cond_47

    invoke-virtual {v4}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v4

    goto :goto_48

    :cond_47
    const/4 v4, 0x0

    :goto_48
    invoke-virtual {v8, v4}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v4

    iput-boolean v4, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    .line 203
    iget-object v4, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    invoke-interface {v4}, Ljava/util/Map;->clear()V

    .line 204
    iput v7, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    .line 208
    iget-boolean v4, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    const/4 v8, 0x1

    if-eqz v4, :cond_cb

    .line 209
    invoke-static {v6}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v4

    if-nez v4, :cond_e9

    invoke-virtual {v6}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v4

    invoke-virtual {v4}, Ljava/lang/String;->isEmpty()Z

    move-result v4

    if-eqz v4, :cond_6c

    goto/16 :goto_e9

    .line 212
    :cond_6c
    const-string v4, ","

    invoke-virtual {v6, v4}, Ljava/lang/String;->split(Ljava/lang/String;)[Ljava/lang/String;

    move-result-object v4

    .line 213
    array-length v5, v4

    move v6, v7

    :goto_74
    if-ge v6, v5, :cond_c3

    aget-object v9, v4, v6

    .line 214
    const-string v10, ":"

    const/4 v11, 0x2

    invoke-virtual {v9, v10, v11}, Ljava/lang/String;->split(Ljava/lang/String;I)[Ljava/lang/String;

    move-result-object v10

    .line 215
    array-length v12, v10

    if-eq v12, v11, :cond_83

    goto :goto_c0

    .line 217
    :cond_83
    aget-object v11, v10, v7

    invoke-virtual {v11}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v11

    .line 218
    aget-object v10, v10, v8

    invoke-virtual {v10}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v10

    .line 219
    invoke-virtual {v11}, Ljava/lang/String;->isEmpty()Z

    move-result v12

    if-nez v12, :cond_c0

    invoke-virtual {v10}, Ljava/lang/String;->isEmpty()Z

    move-result v12
    :try_end_99
    .catch Ljava/lang/Exception; {:try_start_2 .. :try_end_99} :catch_11f

    if-eqz v12, :cond_9c

    goto :goto_c0

    .line 222
    :cond_9c
    :try_start_9c
    iget-object v12, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    invoke-static {v10}, Ljava/lang/Integer;->parseInt(Ljava/lang/String;)I

    move-result v10

    invoke-static {v10}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v10

    invoke-interface {v12, v11, v10}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    :try_end_a9
    .catch Ljava/lang/NumberFormatException; {:try_start_9c .. :try_end_a9} :catch_aa
    .catch Ljava/lang/Exception; {:try_start_9c .. :try_end_a9} :catch_11f

    goto :goto_c0

    .line 224
    :catch_aa
    :try_start_aa
    new-instance v10, Ljava/lang/StringBuilder;

    invoke-direct {v10}, Ljava/lang/StringBuilder;-><init>()V

    const-string v11, "Ignoring invalid per-app thermal profile: "

    invoke-virtual {v10, v11}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v10

    invoke-virtual {v10, v9}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v9

    invoke-virtual {v9}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v9

    invoke-static {v0, v9}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I

    :cond_c0
    :goto_c0
    add-int/lit8 v6, v6, 0x1

    goto :goto_74

    .line 227
    :cond_c3
    iget-object v4, p0, Lcom/thermalzk/ThermalHook;->mThermalConfigMap:Ljava/util/Map;

    invoke-interface {v4}, Ljava/util/Map;->isEmpty()Z

    move-result v4

    xor-int/2addr v8, v4

    goto :goto_ea

    .line 230
    :cond_cb
    invoke-static {v5}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v4

    if-nez v4, :cond_e9

    invoke-virtual {v5}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v4

    invoke-virtual {v4}, Ljava/lang/String;->isEmpty()Z

    move-result v4
    :try_end_d9
    .catch Ljava/lang/Exception; {:try_start_aa .. :try_end_d9} :catch_11f

    if-eqz v4, :cond_dc

    goto :goto_e9

    .line 234
    :cond_dc
    :try_start_dc
    invoke-virtual {v5}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v4

    invoke-static {v4}, Ljava/lang/Integer;->parseInt(Ljava/lang/String;)I

    move-result v4

    iput v4, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I
    :try_end_e6
    .catch Ljava/lang/NumberFormatException; {:try_start_dc .. :try_end_e6} :catch_e7
    .catch Ljava/lang/Exception; {:try_start_dc .. :try_end_e6} :catch_11f

    goto :goto_ea

    .line 237
    :catch_e7
    :try_start_e7
    iput v7, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    :cond_e9
    :goto_e9
    move v8, v7

    .line 244
    :goto_ea
    iget-boolean v4, p0, Lcom/thermalzk/ThermalHook;->mPerAppMode:Z

    if-nez v4, :cond_f8

    if-eqz v8, :cond_f8

    iget v5, p0, Lcom/thermalzk/ThermalHook;->mGlobalSconfigValue:I

    if-nez v5, :cond_f8

    .line 245
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->enterGlobalZeroIdle()V

    goto :goto_125

    .line 249
    :cond_f8
    iput-boolean v8, p0, Lcom/thermalzk/ThermalHook;->mIsHookEnabled:Z

    if-nez v8, :cond_104

    .line 252
    iput-boolean v7, p0, Lcom/thermalzk/ThermalHook;->mGlobalZeroApplied:Z

    .line 253
    const-string v1, "thermal configuration is incomplete or invalid"

    invoke-direct {p0, v3, v1}, Lcom/thermalzk/ThermalHook;->disableHook(ZLjava/lang/String;)V

    goto :goto_125

    .line 258
    :cond_104
    iput-boolean v7, p0, Lcom/thermalzk/ThermalHook;->mGlobalZeroApplied:Z

    .line 262
    iget-boolean v5, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    if-eqz v5, :cond_117

    if-eqz v3, :cond_117

    if-nez v1, :cond_117

    if-eqz v4, :cond_117

    if-eqz v2, :cond_117

    .line 264
    invoke-static {v7, v7}, Lcom/miui/powerkeeper/utils/ThermalStoreUtils;->comunicateWithNative(IZ)V

    .line 265
    iput-boolean v7, p0, Lcom/thermalzk/ThermalHook;->mIsCustomApplied:Z

    .line 269
    :cond_117
    iget-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    if-eqz v1, :cond_125

    .line 270
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->applyCurrentMode()V
    :try_end_11e
    .catch Ljava/lang/Exception; {:try_start_e7 .. :try_end_11e} :catch_11f

    goto :goto_125

    :catch_11f
    move-exception p0

    .line 273
    const-string v1, "Error updating config"

    invoke-static {v0, v1, p0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_125
    :goto_125
    return-void
.end method


# virtual methods
.method public declared-synchronized init()V
    .registers 6

    monitor-enter p0

    .line 99
    :try_start_1
    iget-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mInitialized:Z
    :try_end_3
    .catchall {:try_start_1 .. :try_end_3} :catchall_a8

    if-eqz v0, :cond_7

    monitor-exit p0

    return-void

    .line 104
    :cond_7
    :try_start_7
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->applyInitialZeroOnce()V

    .line 106
    invoke-static {}, Lcom/miui/powerkeeper/PowerKeeperManager;->getInstance()Lcom/miui/powerkeeper/PowerKeeperManager;

    move-result-object v0

    if-eqz v0, :cond_15

    .line 107
    invoke-virtual {v0}, Lcom/miui/powerkeeper/PowerKeeperManager;->getEventsAggregator()Lcom/miui/powerkeeper/event/EventsAggregator;

    move-result-object v0

    goto :goto_16

    :cond_15
    const/4 v0, 0x0

    :goto_16
    if-eqz v0, :cond_1d

    .line 109
    iget-object v1, p0, Lcom/thermalzk/ThermalHook;->mHandler:Landroid/os/Handler;

    invoke-virtual {v0, v1}, Lcom/miui/powerkeeper/event/EventsAggregator;->registerForForegroundInfo(Landroid/os/Handler;)V

    .line 114
    :cond_1d
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mContext:Landroid/content/Context;

    const-string v1, "power"

    invoke-virtual {v0, v1}, Landroid/content/Context;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/os/PowerManager;

    const/4 v1, 0x1

    const/4 v2, 0x0

    if-eqz v0, :cond_34

    .line 115
    invoke-virtual {v0}, Landroid/os/PowerManager;->isInteractive()Z

    move-result v0

    if-eqz v0, :cond_32

    goto :goto_34

    :cond_32
    move v0, v2

    goto :goto_35

    :cond_34
    :goto_34
    move v0, v1

    :goto_35
    iput-boolean v0, p0, Lcom/thermalzk/ThermalHook;->mIsScreenOn:Z

    .line 118
    new-instance v0, Landroid/content/IntentFilter;

    invoke-direct {v0}, Landroid/content/IntentFilter;-><init>()V

    .line 119
    const-string v3, "android.intent.action.SCREEN_ON"

    invoke-virtual {v0, v3}, Landroid/content/IntentFilter;->addAction(Ljava/lang/String;)V

    .line 120
    const-string v3, "android.intent.action.SCREEN_OFF"

    invoke-virtual {v0, v3}, Landroid/content/IntentFilter;->addAction(Ljava/lang/String;)V

    .line 121
    new-instance v3, Lcom/thermalzk/ThermalHook$2;

    invoke-direct {v3, p0}, Lcom/thermalzk/ThermalHook$2;-><init>(Lcom/thermalzk/ThermalHook;)V

    iput-object v3, p0, Lcom/thermalzk/ThermalHook;->mScreenReceiver:Landroid/content/BroadcastReceiver;

    .line 131
    iget-object v4, p0, Lcom/thermalzk/ThermalHook;->mContext:Landroid/content/Context;

    invoke-virtual {v4, v3, v0}, Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;)Landroid/content/Intent;

    .line 133
    new-instance v0, Lcom/thermalzk/ThermalHook$3;

    iget-object v3, p0, Lcom/thermalzk/ThermalHook;->mHandler:Landroid/os/Handler;

    invoke-direct {v0, p0, v3}, Lcom/thermalzk/ThermalHook$3;-><init>(Lcom/thermalzk/ThermalHook;Landroid/os/Handler;)V

    iput-object v0, p0, Lcom/thermalzk/ThermalHook;->mSettingsObserver:Landroid/database/ContentObserver;

    .line 140
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mContext:Landroid/content/Context;

    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    const-string v3, "zk_thermal_perapp"

    invoke-static {v3}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v3

    iget-object v4, p0, Lcom/thermalzk/ThermalHook;->mSettingsObserver:Landroid/database/ContentObserver;

    invoke-virtual {v0, v3, v2, v4}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    .line 141
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mContext:Landroid/content/Context;

    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    const-string v3, "zk_thermal_profiles"

    invoke-static {v3}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v3

    iget-object v4, p0, Lcom/thermalzk/ThermalHook;->mSettingsObserver:Landroid/database/ContentObserver;

    invoke-virtual {v0, v3, v2, v4}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    .line 142
    iget-object v0, p0, Lcom/thermalzk/ThermalHook;->mContext:Landroid/content/Context;

    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    const-string v3, "zk_thermal_sconfig"

    invoke-static {v3}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v3

    iget-object v4, p0, Lcom/thermalzk/ThermalHook;->mSettingsObserver:Landroid/database/ContentObserver;

    invoke-virtual {v0, v3, v2, v4}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    .line 144
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->setupFileObserver()V

    .line 145
    invoke-direct {p0}, Lcom/thermalzk/ThermalHook;->updateConfig()V

    .line 146
    iput-boolean v1, p0, Lcom/thermalzk/ThermalHook;->mInitialized:Z

    .line 148
    const-string v0, "ThermalHook"

    const-string v1, "ThermalHook initialized successfully with Screen-State support"

    invoke-static {v0, v1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I
    :try_end_9d
    .catch Ljava/lang/Exception; {:try_start_7 .. :try_end_9d} :catch_9e
    .catchall {:try_start_7 .. :try_end_9d} :catchall_a8

    goto :goto_a6

    :catch_9e
    move-exception v0

    .line 150
    :try_start_9f
    const-string v1, "ThermalHook"

    const-string v2, "Failed to initialize ThermalHook"

    invoke-static {v1, v2, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I
    :try_end_a6
    .catchall {:try_start_9f .. :try_end_a6} :catchall_a8

    .line 152
    :goto_a6
    monitor-exit p0

    return-void

    :catchall_a8
    move-exception v0

    :try_start_a9
    monitor-exit p0
    :try_end_aa
    .catchall {:try_start_a9 .. :try_end_aa} :catchall_a8

    throw v0
.end method
