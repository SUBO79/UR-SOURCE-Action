.class public final Lcom/ur/manager/UrHmaPolicyBridge;
.super Ljava/lang/Object;
.source "UrHmaPolicyBridge.java"


# annotations
.annotation system Ldalvik/annotation/MemberClasses;
    value = {
        Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;,
        Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;,
        Lcom/ur/manager/UrHmaPolicyBridge$PolicyUpdateReceiver;
    }
.end annotation


# static fields
.field private static final ACCESS_CONFIG_PERMISSION:Ljava/lang/String; = "org.ur.teemanager.permission.ACCESS_CONFIG"

.field private static final ACTION_HMA_POLICY_CHANGED:Ljava/lang/String; = "com.ur.manager.action.HMA_POLICY_CHANGED"

.field private static final APP_LIST_MODE_BLACKLIST:Ljava/lang/String; = "blacklist"

.field private static final APP_LIST_MODE_WHITELIST:Ljava/lang/String; = "whitelist"

.field private static final AUTHORITY:Ljava/lang/String; = "com.ur.manager.spoof"

.field private static final EXTRA_CONFIG_VERSION:Ljava/lang/String; = "configVersion"

.field private static final EXTRA_HMA_ACCESSIBILITY:Ljava/lang/String; = "hmaAccessibility"

.field private static final EXTRA_HMA_APP_LIST_MODE:Ljava/lang/String; = "hmaAppListMode"

.field private static final EXTRA_HMA_DEV_OPTIONS:Ljava/lang/String; = "hmaDevOptions"

.field private static final EXTRA_HMA_ENABLED:Ljava/lang/String; = "hmaEnabled"

.field private static final EXTRA_HMA_EXTRA_HIDDEN_PACKAGES:Ljava/lang/String; = "hmaExtraHiddenPackages"

.field private static final EXTRA_HMA_EXTRA_VISIBLE_PACKAGES:Ljava/lang/String; = "hmaExtraVisiblePackages"

.field private static final EXTRA_HMA_PACKAGES:Ljava/lang/String; = "hmaPackages"

.field private static final EXTRA_HMA_RULE_FLAGS:Ljava/lang/String; = "hmaRuleFlags"

.field private static final EXTRA_HMA_RULE_HIDDEN_PACKAGES:Ljava/lang/String; = "hmaRuleHiddenPackages"

.field private static final EXTRA_HMA_RULE_PACKAGES:Ljava/lang/String; = "hmaRulePackages"

.field private static final EXTRA_HMA_RULE_VISIBLE_PACKAGES:Ljava/lang/String; = "hmaRuleVisiblePackages"

.field private static final EXTRA_HMA_WHITELIST_APP_LIST:Ljava/lang/String; = "hmaWhitelistAppList"

.field private static final FIRST_APPLICATION_UID:I = 0x2710

.field private static final FLAG_ACCESSIBILITY:I = 0x4

.field private static final FLAG_APP_LIST_BLACKLIST:I = 0x8

.field private static final FLAG_APP_LIST_PRIVACY:I = 0x1

.field private static final FLAG_DEV_OPTIONS:I = 0x2

.field private static final LOCK:Ljava/lang/Object;

.field private static final MANAGER_PACKAGE:Ljava/lang/String; = "com.ur.manager"

.field private static final METHOD_GET_SPOOF_SNAPSHOT:Ljava/lang/String; = "get_spoof_snapshot"

.field private static final NAMESPACE_GLOBAL:Ljava/lang/String; = "global"

.field private static final NAMESPACE_SECURE:Ljava/lang/String; = "secure"

.field private static final NAMESPACE_SYSTEM:Ljava/lang/String; = "system"

.field private static final POLICY_UPDATE_RECEIVER:Landroid/content/BroadcastReceiver;

.field private static final RULES:Ljava/util/LinkedHashMap;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;",
            ">;"
        }
    .end annotation
.end field

.field private static final SETTINGS_AUTHORITY:Ljava/lang/String; = "settings"

.field private static final SETTINGS_PROVIDER_PACKAGE:Ljava/lang/String; = "com.android.providers.settings"

.field private static final SNAPSHOT_FAILURE_BACKOFF_MS:J = 0x2710L

.field private static final TAG:Ljava/lang/String; = "UrHmaPolicy"

.field private static final UID_ROOT:I = 0x0

.field private static final UID_SHELL:I = 0x7d0

.field private static final UID_SYSTEM:I = 0x3e8

.field private static sConfigVersion:J

.field private static sHmaEnabled:Z

.field private static sLastFailureUptime:J

.field private static sLoaded:Z

.field private static sReceiverRegistered:Z


# direct methods
.method static constructor <clinit>()V
    .registers 2

    .line 59
    new-instance v0, Ljava/lang/Object;

    invoke-direct {v0}, Ljava/lang/Object;-><init>()V

    sput-object v0, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    .line 60
    new-instance v0, Ljava/util/LinkedHashMap;

    invoke-direct {v0}, Ljava/util/LinkedHashMap;-><init>()V

    sput-object v0, Lcom/ur/manager/UrHmaPolicyBridge;->RULES:Ljava/util/LinkedHashMap;

    .line 61
    new-instance v0, Lcom/ur/manager/UrHmaPolicyBridge$PolicyUpdateReceiver;

    const/4 v1, 0x0

    invoke-direct {v0, v1}, Lcom/ur/manager/UrHmaPolicyBridge$PolicyUpdateReceiver;-><init>(Lcom/ur/manager/UrHmaPolicyBridge$1;)V

    sput-object v0, Lcom/ur/manager/UrHmaPolicyBridge;->POLICY_UPDATE_RECEIVER:Landroid/content/BroadcastReceiver;

    const-wide/high16 v0, -0x8000000000000000L

    .line 62
    sput-wide v0, Lcom/ur/manager/UrHmaPolicyBridge;->sConfigVersion:J

    return-void
.end method

.method private constructor <init>()V
    .registers 1

    .line 68
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method static synthetic access$100(Landroid/os/Bundle;)V
    .registers 1

    .line 23
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->applySnapshot(Landroid/os/Bundle;)V

    return-void
.end method

.method private static applySnapshot(Landroid/os/Bundle;)V
    .registers 5

    if-nez p0, :cond_3

    return-void

    .line 399
    :cond_3
    sget-object v0, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 400
    :try_start_6
    new-instance v1, Landroid/os/Bundle;

    invoke-direct {v1, p0}, Landroid/os/Bundle;-><init>(Landroid/os/Bundle;)V

    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J

    move-result-wide v2

    invoke-static {v1, v2, v3}, Lcom/ur/manager/UrHmaPolicyBridge;->updateCacheLocked(Landroid/os/Bundle;J)V

    .line 401
    monitor-exit v0

    return-void

    :catchall_14
    move-exception p0

    monitor-exit v0
    :try_end_16
    .catchall {:try_start_6 .. :try_end_16} :catchall_14

    throw p0
.end method

.method private static boolAt([ZI)Z
    .registers 3

    if-eqz p0, :cond_d

    if-ltz p1, :cond_d

    .line 832
    array-length v0, p0

    if-ge p1, v0, :cond_d

    aget-boolean p0, p0, p1

    if-eqz p0, :cond_d

    const/4 p0, 0x1

    return p0

    :cond_d
    const/4 p0, 0x0

    return p0
.end method

.method private static booleanFromPackageState(Ljava/lang/Object;Ljava/lang/String;)Z
    .registers 5

    const/4 v0, 0x0

    if-nez p0, :cond_4

    return v0

    .line 704
    :cond_4
    :try_start_4
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v1

    new-array v2, v0, [Ljava/lang/Class;

    const/4 v2, 0x0

    invoke-virtual {v1, p1, v2}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object p1

    .line 705
    invoke-virtual {p1, p0, v2}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    .line 706
    instance-of p1, p0, Ljava/lang/Boolean;

    if-eqz p1, :cond_21

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0
    :try_end_1d
    .catchall {:try_start_4 .. :try_end_1d} :catchall_21

    if-eqz p0, :cond_21

    const/4 p0, 0x1

    return p0

    :catchall_21
    :cond_21
    return v0
.end method

.method private static containsPackage(Ljava/util/List;Ljava/lang/String;)Z
    .registers 5
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/util/List<",
            "Ljava/lang/String;",
            ">;",
            "Ljava/lang/String;",
            ")Z"
        }
    .end annotation

    const/4 v0, 0x0

    if-eqz p0, :cond_20

    .line 871
    invoke-static {p1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v1

    if-eqz v1, :cond_a

    goto :goto_20

    :cond_a
    move v1, v0

    .line 874
    :goto_b
    invoke-interface {p0}, Ljava/util/List;->size()I

    move-result v2

    if-ge v1, v2, :cond_20

    .line 875
    invoke-interface {p0, v1}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v2

    invoke-virtual {p1, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-eqz v2, :cond_1d

    const/4 p0, 0x1

    return p0

    :cond_1d
    add-int/lit8 v1, v1, 0x1

    goto :goto_b

    :cond_20
    :goto_20
    return v0
.end method

.method private static containsPackage([Ljava/lang/String;Ljava/lang/String;)Z
    .registers 6

    const/4 v0, 0x0

    if-eqz p0, :cond_1b

    .line 883
    invoke-static {p1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v1

    if-eqz v1, :cond_a

    goto :goto_1b

    .line 886
    :cond_a
    array-length v1, p0

    move v2, v0

    :goto_c
    if-ge v2, v1, :cond_1b

    aget-object v3, p0, v2

    .line 887
    invoke-virtual {p1, v3}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v3

    if-eqz v3, :cond_18

    const/4 p0, 0x1

    return p0

    :cond_18
    add-int/lit8 v2, v2, 0x1

    goto :goto_c

    :cond_1b
    :goto_1b
    return v0
.end method

.method private static ensureLoaded()Z
    .registers 2

    .line 323
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig()Z

    move-result v0

    if-nez v0, :cond_8

    const/4 v0, 0x0

    return v0

    .line 326
    :cond_8
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeInitializeForCurrentProcess()V

    .line 327
    sget-object v0, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 328
    :try_start_e
    sget-boolean v1, Lcom/ur/manager/UrHmaPolicyBridge;->sLoaded:Z

    monitor-exit v0

    return v1

    :catchall_12
    move-exception v1

    .line 329
    monitor-exit v0
    :try_end_14
    .catchall {:try_start_e .. :try_end_14} :catchall_12

    throw v1
.end method

.method private static fetchSnapshot(Landroid/content/Context;)Landroid/os/Bundle;
    .registers 5

    .line 382
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->normalizeContext(Landroid/content/Context;)Landroid/content/Context;

    move-result-object p0

    const/4 v0, 0x0

    if-eqz p0, :cond_37

    .line 383
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig(Landroid/content/Context;)Z

    move-result v1

    if-nez v1, :cond_e

    goto :goto_37

    .line 387
    :cond_e
    :try_start_e
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v1

    const-string v2, "content://com.ur.manager.spoof"

    .line 388
    invoke-static {v2}, Landroid/net/Uri;->parse(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v2

    const-string v3, "get_spoof_snapshot"

    invoke-virtual {v1, v2, v3, v0, v0}, Landroid/content/ContentResolver;->call(Landroid/net/Uri;Ljava/lang/String;Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;

    move-result-object p0
    :try_end_1e
    .catchall {:try_start_e .. :try_end_1e} :catchall_1f

    return-object p0

    :catchall_1f
    move-exception v1

    .line 390
    new-instance v2, Ljava/lang/StringBuilder;

    const-string v3, "Unable to fetch HMA snapshot in "

    invoke-direct {v2, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object p0

    invoke-virtual {v2, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    const-string v2, "UrHmaPolicy"

    invoke-static {v2, p0, v1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_37
    :goto_37
    return-object v0
.end method

.method private static findContext()Landroid/content/Context;
    .registers 5

    const/4 v0, 0x0

    .line 752
    :try_start_1
    const-string v1, "android.app.ActivityThread"

    invoke-static {v1}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v1

    .line 753
    const-string v2, "currentApplication"

    const/4 v3, 0x0

    new-array v4, v3, [Ljava/lang/Class;

    invoke-virtual {v1, v2, v0}, Ljava/lang/Class;->getDeclaredMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v2

    .line 754
    invoke-virtual {v2, v0, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    .line 755
    instance-of v4, v2, Landroid/content/Context;

    if-eqz v4, :cond_1b

    .line 756
    check-cast v2, Landroid/content/Context;

    return-object v2

    .line 758
    :cond_1b
    const-string v2, "currentActivityThread"

    new-array v4, v3, [Ljava/lang/Class;

    invoke-virtual {v1, v2, v0}, Ljava/lang/Class;->getDeclaredMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v1

    .line 759
    invoke-virtual {v1, v0, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    if-eqz v1, :cond_40

    .line 761
    invoke-virtual {v1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v2

    const-string v4, "getSystemContext"

    new-array v3, v3, [Ljava/lang/Class;

    invoke-virtual {v2, v4, v0}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v2

    .line 762
    invoke-virtual {v2, v1, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    .line 763
    instance-of v2, v1, Landroid/content/Context;

    if-eqz v2, :cond_40

    .line 764
    check-cast v1, Landroid/content/Context;
    :try_end_3f
    .catchall {:try_start_1 .. :try_end_3f} :catchall_40

    return-object v1

    :catchall_40
    :cond_40
    return-object v0
.end method

.method private static firstRuleForCallers([Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;
    .registers 6

    const/4 v0, 0x0

    if-eqz p0, :cond_2d

    .line 475
    array-length v1, p0

    if-nez v1, :cond_7

    goto :goto_2d

    .line 478
    :cond_7
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->ensureLoaded()Z

    move-result v1

    if-nez v1, :cond_e

    return-object v0

    .line 481
    :cond_e
    sget-object v1, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v1

    .line 482
    :try_start_11
    sget-boolean v2, Lcom/ur/manager/UrHmaPolicyBridge;->sHmaEnabled:Z

    if-nez v2, :cond_17

    .line 483
    monitor-exit v1

    return-object v0

    .line 485
    :cond_17
    array-length v2, p0

    const/4 v3, 0x0

    :goto_19
    if-ge v3, v2, :cond_28

    aget-object v4, p0, v3

    .line 486
    invoke-static {v4}, Lcom/ur/manager/UrHmaPolicyBridge;->ruleForCallerLocked(Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object v4

    if-eqz v4, :cond_25

    .line 488
    monitor-exit v1

    return-object v4

    :cond_25
    add-int/lit8 v3, v3, 0x1

    goto :goto_19

    .line 491
    :cond_28
    monitor-exit v1

    return-object v0

    :catchall_2a
    move-exception p0

    monitor-exit v1
    :try_end_2c
    .catchall {:try_start_11 .. :try_end_2c} :catchall_2a

    throw p0

    :cond_2d
    :goto_2d
    return-object v0
.end method

.method private static firstRuleForCallersFast([Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;
    .registers 6

    const/4 v0, 0x0

    if-eqz p0, :cond_2b

    .line 496
    array-length v1, p0

    if-nez v1, :cond_7

    goto :goto_2b

    .line 499
    :cond_7
    sget-object v1, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v1

    .line 500
    :try_start_a
    sget-boolean v2, Lcom/ur/manager/UrHmaPolicyBridge;->sLoaded:Z

    if-eqz v2, :cond_26

    sget-boolean v2, Lcom/ur/manager/UrHmaPolicyBridge;->sHmaEnabled:Z

    if-nez v2, :cond_13

    goto :goto_26

    .line 503
    :cond_13
    array-length v2, p0

    const/4 v3, 0x0

    :goto_15
    if-ge v3, v2, :cond_24

    aget-object v4, p0, v3

    .line 504
    invoke-static {v4}, Lcom/ur/manager/UrHmaPolicyBridge;->ruleForCallerLocked(Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object v4

    if-eqz v4, :cond_21

    .line 506
    monitor-exit v1

    return-object v4

    :cond_21
    add-int/lit8 v3, v3, 0x1

    goto :goto_15

    .line 509
    :cond_24
    monitor-exit v1

    return-object v0

    .line 501
    :cond_26
    :goto_26
    monitor-exit v1

    return-object v0

    :catchall_28
    move-exception p0

    .line 509
    monitor-exit v1
    :try_end_2a
    .catchall {:try_start_a .. :try_end_2a} :catchall_28

    throw p0

    :cond_2b
    :goto_2b
    return-object v0
.end method

.method private static flagsAt([II)I
    .registers 3

    if-eqz p0, :cond_a

    if-ltz p1, :cond_a

    .line 836
    array-length v0, p0

    if-ge p1, v0, :cond_a

    aget p0, p0, p1

    return p0

    :cond_a
    const/4 p0, 0x0

    return p0
.end method

.method private static getCallingPackages(Ljava/lang/Object;I)[Ljava/lang/String;
    .registers 3

    .line 660
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->packageNameFromIdentity(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object p0

    .line 661
    invoke-static {p0}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    if-nez v0, :cond_f

    .line 662
    filled-new-array {p0}, [Ljava/lang/String;

    move-result-object p0

    return-object p0

    .line 664
    :cond_f
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result p0

    if-eqz p0, :cond_27

    invoke-static {p1}, Lcom/ur/manager/UrHmaPolicyBridge;->isUidEligible(I)Z

    move-result p0

    if-eqz p0, :cond_27

    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig()Z

    move-result p0

    if-nez p0, :cond_22

    goto :goto_27

    .line 667
    :cond_22
    invoke-static {p1}, Lcom/ur/manager/UrHmaPolicyBridge;->getPackagesForUid(I)[Ljava/lang/String;

    move-result-object p0

    return-object p0

    :cond_27
    :goto_27
    const/4 p0, 0x0

    .line 665
    new-array p0, p0, [Ljava/lang/String;

    return-object p0
.end method

.method private static getPackagesForUid(I)[Ljava/lang/String;
    .registers 2

    .line 713
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result v0

    if-eqz v0, :cond_18

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isUidEligible(I)Z

    move-result v0

    if-eqz v0, :cond_18

    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig()Z

    move-result v0

    if-nez v0, :cond_13

    goto :goto_18

    .line 716
    :cond_13
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->resolvePackagesForUid(I)[Ljava/lang/String;

    move-result-object p0

    return-object p0

    :cond_18
    :goto_18
    const/4 p0, 0x0

    .line 714
    new-array p0, p0, [Ljava/lang/String;

    return-object p0
.end method

.method private static hasLoadedEnabledPolicy()Z
    .registers 2

    .line 563
    sget-object v0, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 564
    :try_start_3
    sget-boolean v1, Lcom/ur/manager/UrHmaPolicyBridge;->sLoaded:Z

    if-eqz v1, :cond_15

    sget-boolean v1, Lcom/ur/manager/UrHmaPolicyBridge;->sHmaEnabled:Z

    if-eqz v1, :cond_15

    sget-object v1, Lcom/ur/manager/UrHmaPolicyBridge;->RULES:Ljava/util/LinkedHashMap;

    invoke-virtual {v1}, Ljava/util/LinkedHashMap;->isEmpty()Z

    move-result v1

    if-nez v1, :cond_15

    const/4 v1, 0x1

    goto :goto_16

    :cond_15
    const/4 v1, 0x0

    :goto_16
    monitor-exit v0

    return v1

    :catchall_18
    move-exception v1

    .line 565
    monitor-exit v0
    :try_end_1a
    .catchall {:try_start_3 .. :try_end_1a} :catchall_18

    throw v1
.end method

.method private static isBootCompleted()Z
    .registers 2

    .line 788
    const-string v0, "sys.boot_completed"

    const/4 v1, 0x0

    invoke-static {v0, v1}, Lcom/ur/manager/UrHmaPolicyBridge;->readBooleanProperty(Ljava/lang/String;Z)Z

    move-result v0

    if-nez v0, :cond_13

    const-string v0, "dev.bootcomplete"

    .line 789
    invoke-static {v0, v1}, Lcom/ur/manager/UrHmaPolicyBridge;->readBooleanProperty(Ljava/lang/String;Z)Z

    move-result v0

    if-eqz v0, :cond_12

    goto :goto_13

    :cond_12
    return v1

    :cond_13
    :goto_13
    const/4 v0, 0x1

    return v0
.end method

.method private static isCoreVisiblePackage(Ljava/lang/String;)Z
    .registers 2

    .line 895
    const-string v0, "android"

    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_43

    const-string v0, "com.android.providers.settings"

    .line 896
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_43

    const-string v0, "com.android.providers.media"

    .line 897
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_43

    const-string v0, "com.android.providers.downloads"

    .line 898
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_43

    const-string v0, "com.android.permissioncontroller"

    .line 899
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_43

    const-string v0, "com.google.android.permissioncontroller"

    .line 900
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_43

    const-string v0, "com.android.systemui"

    .line 901
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_43

    const-string v0, "com.ur.manager"

    .line 902
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_41

    goto :goto_43

    :cond_41
    const/4 p0, 0x0

    return p0

    :cond_43
    :goto_43
    const/4 p0, 0x1

    return p0
.end method

.method private static isManagerCaller([Ljava/lang/String;)Z
    .registers 6

    const/4 v0, 0x0

    if-eqz p0, :cond_1e

    .line 739
    array-length v1, p0

    if-nez v1, :cond_7

    goto :goto_1e

    .line 742
    :cond_7
    array-length v1, p0

    move v2, v0

    :goto_9
    if-ge v2, v1, :cond_1e

    aget-object v3, p0, v2

    .line 743
    const-string v4, "com.ur.manager"

    invoke-static {v3}, Lcom/ur/manager/UrHmaPolicyBridge;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v3

    invoke-virtual {v4, v3}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v3

    if-eqz v3, :cond_1b

    const/4 p0, 0x1

    return p0

    :cond_1b
    add-int/lit8 v2, v2, 0x1

    goto :goto_9

    :cond_1e
    :goto_1e
    return v0
.end method

.method public static isManagerCallerUid(I)Z
    .registers 1

    .line 122
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->resolvePackagesForUid(I)[Ljava/lang/String;

    move-result-object p0

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isManagerCaller([Ljava/lang/String;)Z

    move-result p0

    return p0
.end method

.method private static isReadyForExternalConfig()Z
    .registers 1

    .line 793
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->findContext()Landroid/content/Context;

    move-result-object v0

    if-eqz v0, :cond_e

    .line 794
    invoke-static {v0}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig(Landroid/content/Context;)Z

    move-result v0

    if-eqz v0, :cond_e

    const/4 v0, 0x1

    return v0

    :cond_e
    const/4 v0, 0x0

    return v0
.end method

.method private static isReadyForExternalConfig(Landroid/content/Context;)Z
    .registers 2

    .line 798
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isBootCompleted()Z

    move-result v0

    if-eqz v0, :cond_e

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isUserUnlocked(Landroid/content/Context;)Z

    move-result p0

    if-eqz p0, :cond_e

    const/4 p0, 0x1

    return p0

    :cond_e
    const/4 p0, 0x0

    return p0
.end method

.method private static isRuntimeEnabled()Z
    .registers 1

    const/4 v0, 0x1

    return v0
.end method

.method private static isSystemServerContext(Landroid/content/Context;)Z
    .registers 3

    if-eqz p0, :cond_18

    const/16 v0, 0x3e8

    .line 783
    invoke-static {}, Landroid/os/Process;->myUid()I

    move-result v1

    if-ne v0, v1, :cond_18

    const-string v0, "android"

    .line 784
    invoke-virtual {p0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object p0

    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_18

    const/4 p0, 0x1

    return p0

    :cond_18
    const/4 p0, 0x0

    return p0
.end method

.method private static isUidEligible(I)Z
    .registers 2

    const/16 v0, 0x2710

    if-lt p0, v0, :cond_10

    if-eqz p0, :cond_10

    const/16 v0, 0x3e8

    if-eq p0, v0, :cond_10

    const/16 v0, 0x7d0

    if-eq p0, v0, :cond_10

    const/4 p0, 0x1

    return p0

    :cond_10
    const/4 p0, 0x0

    return p0
.end method

.method private static isUserUnlocked(Landroid/content/Context;)Z
    .registers 3

    const/4 v0, 0x0

    .line 807
    :try_start_1
    const-string v1, "user"

    invoke-virtual {p0, v1}, Landroid/content/Context;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;

    move-result-object p0

    .line 808
    instance-of v1, p0, Landroid/os/UserManager;

    if-eqz v1, :cond_12

    .line 809
    check-cast p0, Landroid/os/UserManager;

    invoke-virtual {p0}, Landroid/os/UserManager;->isUserUnlocked()Z

    move-result p0
    :try_end_11
    .catchall {:try_start_1 .. :try_end_11} :catchall_12

    return p0

    :catchall_12
    :cond_12
    return v0
.end method

.method public static maybeExecuteSettingsCallAsManager(Landroid/content/ContentInterface;Ljava/lang/Object;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;
    .registers 6

    const/4 p0, 0x0

    return-object p0
.end method

.method public static maybeFilterPackageStateMapForCallingUid(Landroid/util/ArrayMap;)Landroid/util/ArrayMap;
    .registers 8

    const/4 v0, 0x0

    if-nez p0, :cond_4

    return-object v0

    .line 297
    :cond_4
    invoke-static {}, Landroid/os/Binder;->getCallingUid()I

    move-result v1

    .line 298
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result v2

    if-eqz v2, :cond_64

    invoke-static {v1}, Lcom/ur/manager/UrHmaPolicyBridge;->isUidEligible(I)Z

    move-result v2

    if-eqz v2, :cond_64

    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->hasLoadedEnabledPolicy()Z

    move-result v2

    if-nez v2, :cond_1b

    goto :goto_64

    .line 301
    :cond_1b
    invoke-static {v1}, Lcom/ur/manager/UrHmaPolicyBridge;->resolvePackagesForUid(I)[Ljava/lang/String;

    move-result-object v1

    .line 302
    invoke-static {v1}, Lcom/ur/manager/UrHmaPolicyBridge;->firstRuleForCallersFast([Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object v2

    if-eqz v2, :cond_64

    .line 303
    invoke-virtual {v2}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->hasAppListPrivacy()Z

    move-result v3

    if-nez v3, :cond_2c

    goto :goto_64

    .line 307
    :cond_2c
    invoke-virtual {p0}, Landroid/util/ArrayMap;->size()I

    move-result v3

    add-int/lit8 v3, v3, -0x1

    :goto_32
    if-ltz v3, :cond_60

    .line 308
    invoke-virtual {p0, v3}, Landroid/util/ArrayMap;->keyAt(I)Ljava/lang/Object;

    move-result-object v4

    .line 309
    invoke-virtual {p0, v3}, Landroid/util/ArrayMap;->valueAt(I)Ljava/lang/Object;

    move-result-object v5

    .line 310
    instance-of v6, v4, Ljava/lang/String;

    if-eqz v6, :cond_43

    check-cast v4, Ljava/lang/String;

    goto :goto_47

    :cond_43
    invoke-static {v5}, Lcom/ur/manager/UrHmaPolicyBridge;->packageNameFromPackageState(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object v4

    .line 311
    :goto_47
    const-string v6, "isSystem"

    invoke-static {v5, v6}, Lcom/ur/manager/UrHmaPolicyBridge;->booleanFromPackageState(Ljava/lang/Object;Ljava/lang/String;)Z

    move-result v5

    .line 312
    invoke-static {v2, v1, v4, v5}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldHidePackageForRule(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;[Ljava/lang/String;Ljava/lang/String;Z)Z

    move-result v4

    if-eqz v4, :cond_5d

    if-nez v0, :cond_5a

    .line 314
    new-instance v0, Landroid/util/ArrayMap;

    invoke-direct {v0, p0}, Landroid/util/ArrayMap;-><init>(Landroid/util/ArrayMap;)V

    .line 316
    :cond_5a
    invoke-virtual {v0, v3}, Landroid/util/ArrayMap;->removeAt(I)Ljava/lang/Object;

    :cond_5d
    add-int/lit8 v3, v3, -0x1

    goto :goto_32

    :cond_60
    if-nez v0, :cond_63

    goto :goto_64

    :cond_63
    return-object v0

    :cond_64
    :goto_64
    return-object p0
.end method

.method private static maybeInitializeForCurrentProcess()V
    .registers 3

    .line 333
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->findContext()Landroid/content/Context;

    move-result-object v0

    invoke-static {v0}, Lcom/ur/manager/UrHmaPolicyBridge;->normalizeContext(Landroid/content/Context;)Landroid/content/Context;

    move-result-object v0

    if-nez v0, :cond_b

    goto :goto_2e

    .line 338
    :cond_b
    sget-object v1, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v1

    .line 339
    :try_start_e
    sget-boolean v2, Lcom/ur/manager/UrHmaPolicyBridge;->sLoaded:Z

    if-eqz v2, :cond_14

    .line 340
    monitor-exit v1

    return-void

    .line 342
    :cond_14
    sget-boolean v2, Lcom/ur/manager/UrHmaPolicyBridge;->sReceiverRegistered:Z

    .line 343
    monitor-exit v1
    :try_end_17
    .catchall {:try_start_e .. :try_end_17} :catchall_2f

    if-nez v2, :cond_1d

    .line 345
    invoke-static {v0}, Lcom/ur/manager/UrHmaPolicyBridge;->registerPolicySyncReceiver(Landroid/content/Context;)V

    return-void

    .line 348
    :cond_1d
    invoke-static {v0}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig(Landroid/content/Context;)Z

    move-result v1

    if-nez v1, :cond_24

    goto :goto_2e

    .line 351
    :cond_24
    invoke-static {v0}, Lcom/ur/manager/UrHmaPolicyBridge;->isSystemServerContext(Landroid/content/Context;)Z

    move-result v1

    if-nez v1, :cond_2e

    const/4 v1, 0x0

    .line 352
    invoke-static {v0, v1}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeLoadInitialSnapshot(Landroid/content/Context;Z)V

    :cond_2e
    :goto_2e
    return-void

    :catchall_2f
    move-exception v0

    .line 343
    :try_start_30
    monitor-exit v1
    :try_end_31
    .catchall {:try_start_30 .. :try_end_31} :catchall_2f

    throw v0
.end method

.method private static maybeLoadInitialSnapshot(Landroid/content/Context;Z)V
    .registers 9

    if-eqz p0, :cond_40

    .line 357
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig(Landroid/content/Context;)Z

    move-result v0

    if-nez v0, :cond_9

    goto :goto_40

    .line 360
    :cond_9
    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J

    move-result-wide v0

    .line 361
    sget-object v2, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v2

    .line 362
    :try_start_10
    sget-boolean v3, Lcom/ur/manager/UrHmaPolicyBridge;->sLoaded:Z

    if-eqz v3, :cond_16

    .line 363
    monitor-exit v2

    return-void

    :cond_16
    if-nez p1, :cond_2a

    .line 365
    sget-wide v3, Lcom/ur/manager/UrHmaPolicyBridge;->sLastFailureUptime:J

    const-wide/16 v5, 0x0

    cmp-long p1, v3, v5

    if-lez p1, :cond_2a

    sub-long v3, v0, v3

    const-wide/16 v5, 0x2710

    cmp-long p1, v3, v5

    if-gez p1, :cond_2a

    .line 368
    monitor-exit v2

    return-void

    .line 370
    :cond_2a
    monitor-exit v2
    :try_end_2b
    .catchall {:try_start_10 .. :try_end_2b} :catchall_3d

    .line 371
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->fetchSnapshot(Landroid/content/Context;)Landroid/os/Bundle;

    move-result-object p0

    if-nez p0, :cond_39

    .line 373
    monitor-enter v2

    .line 374
    :try_start_32
    sput-wide v0, Lcom/ur/manager/UrHmaPolicyBridge;->sLastFailureUptime:J

    .line 375
    monitor-exit v2

    return-void

    :catchall_36
    move-exception p0

    monitor-exit v2
    :try_end_38
    .catchall {:try_start_32 .. :try_end_38} :catchall_36

    throw p0

    .line 378
    :cond_39
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->applySnapshot(Landroid/os/Bundle;)V

    return-void

    :catchall_3d
    move-exception p0

    .line 370
    :try_start_3e
    monitor-exit v2
    :try_end_3f
    .catchall {:try_start_3e .. :try_end_3f} :catchall_3d

    throw p0

    :cond_40
    :goto_40
    return-void
.end method

.method public static maybeSpoofAccessibilityState(IJ)J
    .registers 3

    .line 290
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldHideAccessibilityForUid(I)Z

    move-result p0

    if-eqz p0, :cond_9

    const-wide/16 p0, 0x0

    return-wide p0

    :cond_9
    return-wide p1
.end method

.method public static maybeSpoofSetting(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;
    .registers 5

    .line 281
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result v0

    if-nez v0, :cond_7

    goto :goto_11

    .line 284
    :cond_7
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->ruleForCaller(Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object p0

    .line 285
    invoke-static {p0, p1, p2}, Lcom/ur/manager/UrHmaPolicyBridge;->replacementFor(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;Ljava/lang/String;Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;

    move-result-object p0

    if-nez p0, :cond_12

    :goto_11
    return-object p3

    .line 286
    :cond_12
    iget-object p0, p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;->value:Ljava/lang/String;

    return-object p0
.end method

.method public static maybeSpoofSettingsCall(Ljava/lang/Object;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;
    .registers 6

    .line 255
    :try_start_0
    const-string v0, "settings"

    invoke-virtual {v0, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_4f

    invoke-static {p2}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result p1

    if-nez p1, :cond_4f

    invoke-static {p3}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result p1

    if-eqz p1, :cond_15

    goto :goto_4f

    .line 258
    :cond_15
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result p1

    if-eqz p1, :cond_4f

    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig()Z

    move-result p1

    if-nez p1, :cond_22

    goto :goto_4f

    .line 261
    :cond_22
    invoke-static {p2}, Lcom/ur/manager/UrHmaPolicyBridge;->namespaceFromSettingsMethod(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p1

    if-nez p1, :cond_29

    goto :goto_4f

    .line 265
    :cond_29
    invoke-static {}, Landroid/os/Binder;->getCallingUid()I

    move-result p2

    invoke-static {p0, p2}, Lcom/ur/manager/UrHmaPolicyBridge;->getCallingPackages(Ljava/lang/Object;I)[Ljava/lang/String;

    move-result-object p0

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->firstRuleForCallers([Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object p0

    .line 266
    invoke-static {p0, p1, p3}, Lcom/ur/manager/UrHmaPolicyBridge;->replacementFor(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;Ljava/lang/String;Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;

    move-result-object p0

    if-nez p0, :cond_3c

    goto :goto_4f

    .line 270
    :cond_3c
    new-instance p1, Landroid/os/Bundle;

    invoke-direct {p1}, Landroid/os/Bundle;-><init>()V

    .line 271
    const-string p2, "value"

    iget-object p0, p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;->value:Ljava/lang/String;

    invoke-virtual {p1, p2, p0}, Landroid/os/Bundle;->putString(Ljava/lang/String;Ljava/lang/String;)V

    .line 272
    const-string p0, "_generation_index"

    const/4 p2, -0x1

    invoke-virtual {p1, p0, p2}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V
    :try_end_4e
    .catchall {:try_start_0 .. :try_end_4e} :catchall_50

    return-object p1

    :cond_4f
    :goto_4f
    return-object p4

    :catchall_50
    move-exception p0

    .line 275
    const-string p1, "UrHmaPolicy"

    const-string p2, "Unable to spoof settings call"

    invoke-static {p1, p2, p0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-object p4
.end method

.method public static maybeSpoofSettingsQuery(Ljava/lang/Object;Landroid/net/Uri;Landroid/database/Cursor;)Landroid/database/Cursor;
    .registers 6

    if-eqz p1, :cond_7a

    .line 216
    :try_start_2
    const-string v0, "settings"

    invoke-virtual {p1}, Landroid/net/Uri;->getAuthority()Ljava/lang/String;

    move-result-object v1

    invoke-virtual {v0, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_f

    goto :goto_7a

    .line 219
    :cond_f
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result v0

    if-eqz v0, :cond_7a

    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig()Z

    move-result v0

    if-nez v0, :cond_1c

    goto :goto_7a

    .line 222
    :cond_1c
    invoke-static {}, Landroid/os/Binder;->getCallingUid()I

    move-result v0

    invoke-static {p0, v0}, Lcom/ur/manager/UrHmaPolicyBridge;->getCallingPackages(Ljava/lang/Object;I)[Ljava/lang/String;

    move-result-object p0

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->firstRuleForCallers([Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object p0

    if-nez p0, :cond_2b

    goto :goto_7a

    .line 226
    :cond_2b
    invoke-virtual {p1}, Landroid/net/Uri;->getPathSegments()Ljava/util/List;

    move-result-object p1

    if-eqz p1, :cond_7a

    .line 227
    invoke-interface {p1}, Ljava/util/List;->isEmpty()Z

    move-result v0

    if-eqz v0, :cond_38

    goto :goto_7a

    :cond_38
    const/4 v0, 0x0

    .line 230
    invoke-interface {p1, v0}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/lang/String;

    .line 231
    invoke-interface {p1}, Ljava/util/List;->size()I

    move-result v1

    const/4 v2, 0x2

    if-lt v1, v2, :cond_6d

    const/4 v1, 0x1

    .line 232
    invoke-interface {p1, v1}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object p1

    check-cast p1, Ljava/lang/String;

    .line 233
    invoke-static {p0, v0, p1}, Lcom/ur/manager/UrHmaPolicyBridge;->replacementFor(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;Ljava/lang/String;Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;

    move-result-object p0

    if-nez p0, :cond_54

    goto :goto_7a

    .line 237
    :cond_54
    new-instance p1, Landroid/database/MatrixCursor;

    const-string v0, "name"

    const-string v2, "value"

    filled-new-array {v0, v2}, [Ljava/lang/String;

    move-result-object v0

    invoke-direct {p1, v0, v1}, Landroid/database/MatrixCursor;-><init>([Ljava/lang/String;I)V

    .line 238
    iget-object v0, p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;->name:Ljava/lang/String;

    iget-object p0, p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;->value:Ljava/lang/String;

    filled-new-array {v0, p0}, [Ljava/lang/Object;

    move-result-object p0

    invoke-virtual {p1, p0}, Landroid/database/MatrixCursor;->addRow([Ljava/lang/Object;)V

    return-object p1

    .line 241
    :cond_6d
    invoke-static {p0, v0, p2}, Lcom/ur/manager/UrHmaPolicyBridge;->spoofSettingsListCursor(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;Ljava/lang/String;Landroid/database/Cursor;)Landroid/database/Cursor;

    move-result-object p0
    :try_end_71
    .catchall {:try_start_2 .. :try_end_71} :catchall_72

    return-object p0

    :catchall_72
    move-exception p0

    .line 243
    const-string p1, "UrHmaPolicy"

    const-string v0, "Unable to spoof settings query"

    invoke-static {p1, v0, p0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_7a
    :goto_7a
    return-object p2
.end method

.method private static namespaceFromSettingsMethod(Ljava/lang/String;)Ljava/lang/String;
    .registers 2

    .line 462
    const-string v0, "GET_global"

    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_b

    .line 463
    const-string p0, "global"

    return-object p0

    .line 465
    :cond_b
    const-string v0, "GET_secure"

    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_16

    .line 466
    const-string p0, "secure"

    return-object p0

    .line 468
    :cond_16
    const-string v0, "GET_system"

    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_21

    .line 469
    const-string p0, "system"

    return-object p0

    :cond_21
    const/4 p0, 0x0

    return-object p0
.end method

.method private static normalizeContext(Landroid/content/Context;)Landroid/content/Context;
    .registers 2

    if-nez p0, :cond_4

    const/4 p0, 0x0

    return-object p0

    .line 777
    :cond_4
    invoke-virtual {p0}, Landroid/content/Context;->getApplicationContext()Landroid/content/Context;

    move-result-object v0

    if-eqz v0, :cond_b

    return-object v0

    :cond_b
    return-object p0
.end method

.method private static packageNameFromIdentity(Ljava/lang/Object;)Ljava/lang/String;
    .registers 5

    .line 671
    instance-of v0, p0, Ljava/lang/String;

    if-eqz v0, :cond_b

    .line 672
    check-cast p0, Ljava/lang/String;

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p0

    return-object p0

    :cond_b
    const/4 v0, 0x0

    if-nez p0, :cond_f

    return-object v0

    .line 678
    :cond_f
    :try_start_f
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v1

    const-string v2, "getPackageName"

    const/4 v3, 0x0

    new-array v3, v3, [Ljava/lang/Class;

    invoke-virtual {v1, v2, v0}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v1

    .line 679
    invoke-virtual {v1, p0, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    .line 680
    instance-of v1, p0, Ljava/lang/String;

    if-eqz v1, :cond_2b

    check-cast p0, Ljava/lang/String;

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p0
    :try_end_2a
    .catchall {:try_start_f .. :try_end_2a} :catchall_2b

    return-object p0

    :catchall_2b
    :cond_2b
    return-object v0
.end method

.method private static packageNameFromPackageState(Ljava/lang/Object;)Ljava/lang/String;
    .registers 5

    const/4 v0, 0x0

    if-nez p0, :cond_4

    return-object v0

    .line 691
    :cond_4
    :try_start_4
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v1

    const-string v2, "getPackageName"

    const/4 v3, 0x0

    new-array v3, v3, [Ljava/lang/Class;

    invoke-virtual {v1, v2, v0}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v1

    .line 692
    invoke-virtual {v1, p0, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    .line 693
    instance-of v1, p0, Ljava/lang/String;

    if-eqz v1, :cond_20

    check-cast p0, Ljava/lang/String;

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p0
    :try_end_1f
    .catchall {:try_start_4 .. :try_end_1f} :catchall_20

    return-object p0

    :catchall_20
    :cond_20
    return-object v0
.end method

.method private static readBooleanProperty(Ljava/lang/String;Z)Z
    .registers 7

    .line 823
    :try_start_0
    const-string v0, "android.os.SystemProperties"

    invoke-static {v0}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v0

    const-string v1, "getBoolean"

    const/4 v2, 0x2

    new-array v2, v2, [Ljava/lang/Class;

    const-class v3, Ljava/lang/String;

    const/4 v4, 0x0

    aput-object v3, v2, v4

    sget-object v3, Ljava/lang/Boolean;->TYPE:Ljava/lang/Class;

    const/4 v4, 0x1

    aput-object v3, v2, v4

    .line 824
    invoke-virtual {v0, v1, v2}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v0

    .line 825
    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v1

    filled-new-array {p0, v1}, [Ljava/lang/Object;

    move-result-object p0

    const/4 v1, 0x0

    invoke-virtual {v0, v1, p0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0
    :try_end_2c
    .catchall {:try_start_0 .. :try_end_2c} :catchall_2d

    return p0

    :catchall_2d
    return p1
.end method

.method public static registerPolicySyncReceiver(Landroid/content/Context;)V
    .registers 7

    .line 72
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->normalizeContext(Landroid/content/Context;)Landroid/content/Context;

    move-result-object p0

    if-nez p0, :cond_7

    goto :goto_3a

    .line 77
    :cond_7
    sget-object v0, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 78
    :try_start_a
    sget-boolean v1, Lcom/ur/manager/UrHmaPolicyBridge;->sReceiverRegistered:Z

    const/4 v2, 0x1

    const/4 v3, 0x0

    if-nez v1, :cond_14

    .line 79
    sput-boolean v2, Lcom/ur/manager/UrHmaPolicyBridge;->sReceiverRegistered:Z

    move v1, v2

    goto :goto_15

    :cond_14
    move v1, v3

    .line 82
    :goto_15
    monitor-exit v0
    :try_end_16
    .catchall {:try_start_a .. :try_end_16} :catchall_5d

    if-nez v1, :cond_22

    .line 84
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isSystemServerContext(Landroid/content/Context;)Z

    move-result v0

    if-nez v0, :cond_3a

    .line 85
    invoke-static {p0, v3}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeLoadInitialSnapshot(Landroid/content/Context;Z)V

    return-void

    .line 90
    :cond_22
    :try_start_22
    new-instance v0, Landroid/content/IntentFilter;

    const-string v1, "com.ur.manager.action.HMA_POLICY_CHANGED"

    invoke-direct {v0, v1}, Landroid/content/IntentFilter;-><init>(Ljava/lang/String;)V

    .line 91
    sget-object v1, Lcom/ur/manager/UrHmaPolicyBridge;->POLICY_UPDATE_RECEIVER:Landroid/content/BroadcastReceiver;

    const-string v4, "org.ur.teemanager.permission.ACCESS_CONFIG"

    const/4 v5, 0x0

    invoke-virtual {p0, v1, v0, v4, v5}, Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;Ljava/lang/String;Landroid/os/Handler;)Landroid/content/Intent;

    .line 97
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isSystemServerContext(Landroid/content/Context;)Z

    move-result v0

    if-nez v0, :cond_3a

    .line 98
    invoke-static {p0, v2}, Lcom/ur/manager/UrHmaPolicyBridge;->maybeLoadInitialSnapshot(Landroid/content/Context;Z)V
    :try_end_3a
    .catchall {:try_start_22 .. :try_end_3a} :catchall_3b

    :cond_3a
    :goto_3a
    return-void

    :catchall_3b
    move-exception v0

    .line 101
    sget-object v1, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v1

    .line 102
    :try_start_3f
    sput-boolean v3, Lcom/ur/manager/UrHmaPolicyBridge;->sReceiverRegistered:Z

    .line 103
    monitor-exit v1
    :try_end_42
    .catchall {:try_start_3f .. :try_end_42} :catchall_5a

    .line 104
    const-string v1, "UrHmaPolicy"

    new-instance v2, Ljava/lang/StringBuilder;

    const-string v3, "Unable to register policy receiver for "

    invoke-direct {v2, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object p0

    invoke-virtual {v2, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v1, p0, v0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-void

    :catchall_5a
    move-exception p0

    .line 103
    :try_start_5b
    monitor-exit v1
    :try_end_5c
    .catchall {:try_start_5b .. :try_end_5c} :catchall_5a

    throw p0

    :catchall_5d
    move-exception p0

    .line 82
    :try_start_5e
    monitor-exit v0
    :try_end_5f
    .catchall {:try_start_5e .. :try_end_5f} :catchall_5d

    throw p0
.end method

.method private static replacementFor(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;Ljava/lang/String;Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;
    .registers 7

    const/4 v0, 0x0

    if-eqz p0, :cond_96

    .line 431
    invoke-static {p1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v1

    if-nez v1, :cond_96

    invoke-static {p2}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v1

    if-eqz v1, :cond_11

    goto/16 :goto_96

    .line 434
    :cond_11
    invoke-virtual {p0}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->hidesDevOptions()Z

    move-result v1

    const-string v2, "secure"

    const-string v3, "0"

    if-eqz v1, :cond_6c

    .line 435
    const-string v1, "global"

    invoke-virtual {v1, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_50

    .line 436
    const-string v1, "adb_enabled"

    invoke-virtual {v1, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :cond_4a

    const-string v1, "adb_wifi_enabled"

    .line 437
    invoke-virtual {v1, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :cond_4a

    const-string v1, "development_settings_enabled"

    .line 438
    invoke-virtual {v1, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_3c

    goto :goto_4a

    .line 441
    :cond_3c
    const-string v1, "hidden_api_policy"

    invoke-virtual {v1, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_50

    .line 442
    new-instance p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;

    invoke-direct {p0, p2, v0}, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;-><init>(Ljava/lang/String;Ljava/lang/String;)V

    return-object p0

    .line 439
    :cond_4a
    :goto_4a
    new-instance p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;

    invoke-direct {p0, p2, v3}, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;-><init>(Ljava/lang/String;Ljava/lang/String;)V

    return-object p0

    .line 445
    :cond_50
    invoke-virtual {v2, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_6c

    const-string v1, "mock_location"

    .line 446
    invoke-virtual {v1, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :cond_66

    const-string v1, "allow_mock_location"

    invoke-virtual {v1, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_6c

    .line 447
    :cond_66
    new-instance p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;

    invoke-direct {p0, p2, v3}, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;-><init>(Ljava/lang/String;Ljava/lang/String;)V

    return-object p0

    .line 450
    :cond_6c
    invoke-virtual {p0}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->hidesAccessibility()Z

    move-result p0

    if-eqz p0, :cond_96

    invoke-virtual {v2, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_96

    .line 451
    const-string p0, "accessibility_enabled"

    invoke-virtual {p0, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_86

    .line 452
    new-instance p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;

    invoke-direct {p0, p2, v3}, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;-><init>(Ljava/lang/String;Ljava/lang/String;)V

    return-object p0

    .line 454
    :cond_86
    const-string p0, "enabled_accessibility_services"

    invoke-virtual {p0, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_96

    .line 455
    new-instance p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;

    const-string p1, ""

    invoke-direct {p0, p2, p1}, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;-><init>(Ljava/lang/String;Ljava/lang/String;)V

    return-object p0

    :cond_96
    :goto_96
    return-object v0
.end method

.method private static resolvePackagesForUid(I)[Ljava/lang/String;
    .registers 7

    const/4 v0, 0x0

    if-gez p0, :cond_6

    .line 721
    new-array p0, v0, [Ljava/lang/String;

    return-object p0

    .line 724
    :cond_6
    :try_start_6
    const-string v1, "android.app.AppGlobals"

    invoke-static {v1}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v1

    .line 725
    const-string v2, "getPackageManager"

    new-array v3, v0, [Ljava/lang/Class;

    const/4 v3, 0x0

    invoke-virtual {v1, v2, v3}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v1

    .line 726
    invoke-virtual {v1, v3, v3}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    if-nez v1, :cond_1e

    .line 728
    new-array p0, v0, [Ljava/lang/String;

    return-object p0

    .line 730
    :cond_1e
    invoke-virtual {v1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v2

    const-string v3, "getPackagesForUid"

    const/4 v4, 0x1

    new-array v4, v4, [Ljava/lang/Class;

    sget-object v5, Ljava/lang/Integer;->TYPE:Ljava/lang/Class;

    aput-object v5, v4, v0

    invoke-virtual {v2, v3, v4}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v2

    .line 731
    invoke-static {p0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p0

    filled-new-array {p0}, [Ljava/lang/Object;

    move-result-object p0

    invoke-virtual {v2, v1, p0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    .line 732
    instance-of v1, p0, [Ljava/lang/String;

    if-eqz v1, :cond_42

    check-cast p0, [Ljava/lang/String;

    return-object p0

    :cond_42
    new-array p0, v0, [Ljava/lang/String;
    :try_end_44
    .catchall {:try_start_6 .. :try_end_44} :catchall_45

    return-object p0

    .line 734
    :catchall_45
    new-array p0, v0, [Ljava/lang/String;

    return-object p0
.end method

.method private static ruleForCaller(Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;
    .registers 4

    .line 541
    invoke-static {p0}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    const/4 v1, 0x0

    if-nez v0, :cond_20

    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->ensureLoaded()Z

    move-result v0

    if-nez v0, :cond_e

    goto :goto_20

    .line 544
    :cond_e
    sget-object v0, Lcom/ur/manager/UrHmaPolicyBridge;->LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 545
    :try_start_11
    sget-boolean v2, Lcom/ur/manager/UrHmaPolicyBridge;->sHmaEnabled:Z

    if-nez v2, :cond_17

    .line 546
    monitor-exit v0

    return-object v1

    .line 548
    :cond_17
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->ruleForCallerLocked(Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object p0

    monitor-exit v0

    return-object p0

    :catchall_1d
    move-exception p0

    .line 549
    monitor-exit v0
    :try_end_1f
    .catchall {:try_start_11 .. :try_end_1f} :catchall_1d

    throw p0

    :cond_20
    :goto_20
    return-object v1
.end method

.method private static ruleForCallerLocked(Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;
    .registers 2

    .line 553
    invoke-static {p0}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    if-nez v0, :cond_28

    const-string v0, "com.ur.manager"

    .line 554
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_28

    const-string v0, "android"

    .line 555
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_28

    const-string v0, "system"

    .line 556
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_1f

    goto :goto_28

    .line 559
    :cond_1f
    sget-object v0, Lcom/ur/manager/UrHmaPolicyBridge;->RULES:Ljava/util/LinkedHashMap;

    invoke-virtual {v0, p0}, Ljava/util/LinkedHashMap;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    return-object p0

    :cond_28
    :goto_28
    const/4 p0, 0x0

    return-object p0
.end method

.method private static rulesFromCompiledSnapshot(Landroid/os/Bundle;[Ljava/lang/String;[I)Ljava/util/LinkedHashMap;
    .registers 12
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/os/Bundle;",
            "[",
            "Ljava/lang/String;",
            "[I)",
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;",
            ">;"
        }
    .end annotation

    .line 598
    new-instance v0, Ljava/util/LinkedHashMap;

    invoke-direct {v0}, Ljava/util/LinkedHashMap;-><init>()V

    .line 599
    const-string v1, "hmaRuleHiddenPackages"

    invoke-virtual {p0, v1}, Landroid/os/Bundle;->getBundle(Ljava/lang/String;)Landroid/os/Bundle;

    move-result-object v1

    .line 600
    const-string v2, "hmaRuleVisiblePackages"

    invoke-virtual {p0, v2}, Landroid/os/Bundle;->getBundle(Ljava/lang/String;)Landroid/os/Bundle;

    move-result-object p0

    const/4 v2, 0x0

    if-nez p1, :cond_16

    move v3, v2

    goto :goto_17

    .line 601
    :cond_16
    array-length v3, p1

    :goto_17
    if-ge v2, v3, :cond_3f

    .line 603
    aget-object v4, p1, v2

    invoke-static {v4}, Lcom/ur/manager/UrHmaPolicyBridge;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v4

    if-nez v4, :cond_22

    goto :goto_3c

    .line 607
    :cond_22
    new-instance v5, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    .line 608
    invoke-static {p2, v2}, Lcom/ur/manager/UrHmaPolicyBridge;->flagsAt([II)I

    move-result v6

    .line 609
    invoke-static {v1, v4}, Lcom/ur/manager/UrHmaPolicyBridge;->stringsFromBundle(Landroid/os/Bundle;Ljava/lang/String;)[Ljava/lang/String;

    move-result-object v7

    .line 610
    invoke-static {p0, v4}, Lcom/ur/manager/UrHmaPolicyBridge;->stringsFromBundle(Landroid/os/Bundle;Ljava/lang/String;)[Ljava/lang/String;

    move-result-object v8

    invoke-direct {v5, v6, v7, v8}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;-><init>(I[Ljava/lang/String;[Ljava/lang/String;)V

    .line 612
    invoke-virtual {v5}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->isEnabled()Z

    move-result v6

    if-eqz v6, :cond_3c

    .line 613
    invoke-virtual {v0, v4, v5}, Ljava/util/LinkedHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    :cond_3c
    :goto_3c
    add-int/lit8 v2, v2, 0x1

    goto :goto_17

    :cond_3f
    return-object v0
.end method

.method private static rulesFromLegacySnapshot(Landroid/os/Bundle;)Ljava/util/LinkedHashMap;
    .registers 15
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/os/Bundle;",
            ")",
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;",
            ">;"
        }
    .end annotation

    .line 620
    new-instance v0, Ljava/util/LinkedHashMap;

    invoke-direct {v0}, Ljava/util/LinkedHashMap;-><init>()V

    .line 621
    const-string v1, "hmaPackages"

    invoke-virtual {p0, v1}, Landroid/os/Bundle;->getStringArray(Ljava/lang/String;)[Ljava/lang/String;

    move-result-object v1

    .line 622
    const-string v2, "hmaWhitelistAppList"

    invoke-virtual {p0, v2}, Landroid/os/Bundle;->getBooleanArray(Ljava/lang/String;)[Z

    move-result-object v2

    .line 623
    const-string v3, "hmaAppListMode"

    invoke-virtual {p0, v3}, Landroid/os/Bundle;->getStringArray(Ljava/lang/String;)[Ljava/lang/String;

    move-result-object v3

    .line 624
    const-string v4, "hmaExtraHiddenPackages"

    invoke-virtual {p0, v4}, Landroid/os/Bundle;->getBundle(Ljava/lang/String;)Landroid/os/Bundle;

    move-result-object v4

    .line 625
    const-string v5, "hmaExtraVisiblePackages"

    invoke-virtual {p0, v5}, Landroid/os/Bundle;->getBundle(Ljava/lang/String;)Landroid/os/Bundle;

    move-result-object v5

    .line 626
    const-string v6, "hmaDevOptions"

    invoke-virtual {p0, v6}, Landroid/os/Bundle;->getBooleanArray(Ljava/lang/String;)[Z

    move-result-object v6

    .line 627
    const-string v7, "hmaAccessibility"

    invoke-virtual {p0, v7}, Landroid/os/Bundle;->getBooleanArray(Ljava/lang/String;)[Z

    move-result-object p0

    const/4 v7, 0x0

    if-nez v1, :cond_34

    move v8, v7

    goto :goto_35

    .line 628
    :cond_34
    array-length v8, v1

    :goto_35
    if-ge v7, v8, :cond_7f

    .line 630
    aget-object v9, v1, v7

    invoke-static {v9}, Lcom/ur/manager/UrHmaPolicyBridge;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v9

    if-nez v9, :cond_40

    goto :goto_7c

    .line 635
    :cond_40
    invoke-static {v2, v7}, Lcom/ur/manager/UrHmaPolicyBridge;->boolAt([ZI)Z

    move-result v10

    .line 638
    invoke-static {v6, v7}, Lcom/ur/manager/UrHmaPolicyBridge;->boolAt([ZI)Z

    move-result v11

    if-eqz v11, :cond_4c

    or-int/lit8 v10, v10, 0x2

    .line 641
    :cond_4c
    invoke-static {p0, v7}, Lcom/ur/manager/UrHmaPolicyBridge;->boolAt([ZI)Z

    move-result v11

    if-eqz v11, :cond_54

    or-int/lit8 v10, v10, 0x4

    .line 644
    :cond_54
    invoke-static {v3, v7}, Lcom/ur/manager/UrHmaPolicyBridge;->stringAt([Ljava/lang/String;I)Ljava/lang/String;

    move-result-object v11

    invoke-static {v11}, Lcom/ur/manager/UrHmaPolicyBridge;->sanitizeAppListMode(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v11

    const-string v12, "blacklist"

    invoke-virtual {v12, v11}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v11

    if-eqz v11, :cond_66

    or-int/lit8 v10, v10, 0x8

    .line 647
    :cond_66
    new-instance v11, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    .line 649
    invoke-static {v4, v9}, Lcom/ur/manager/UrHmaPolicyBridge;->stringsFromBundle(Landroid/os/Bundle;Ljava/lang/String;)[Ljava/lang/String;

    move-result-object v12

    .line 650
    invoke-static {v5, v9}, Lcom/ur/manager/UrHmaPolicyBridge;->stringsFromBundle(Landroid/os/Bundle;Ljava/lang/String;)[Ljava/lang/String;

    move-result-object v13

    invoke-direct {v11, v10, v12, v13}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;-><init>(I[Ljava/lang/String;[Ljava/lang/String;)V

    .line 652
    invoke-virtual {v11}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->isEnabled()Z

    move-result v10

    if-eqz v10, :cond_7c

    .line 653
    invoke-virtual {v0, v9, v11}, Ljava/util/LinkedHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    :cond_7c
    :goto_7c
    add-int/lit8 v7, v7, 0x1

    goto :goto_35

    :cond_7f
    return-object v0
.end method

.method private static sanitizeAppListMode(Ljava/lang/String;)Ljava/lang/String;
    .registers 2

    .line 844
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p0

    .line 845
    const-string v0, "blacklist"

    invoke-virtual {v0, p0}, Ljava/lang/String;->equalsIgnoreCase(Ljava/lang/String;)Z

    move-result p0

    if-eqz p0, :cond_d

    return-object v0

    :cond_d
    const-string p0, "whitelist"

    return-object p0
.end method

.method private static sanitizePackageArray([Ljava/lang/String;Ljava/lang/String;)[Ljava/lang/String;
    .registers 7

    const/4 v0, 0x0

    if-eqz p0, :cond_37

    .line 856
    array-length v1, p0

    if-nez v1, :cond_7

    goto :goto_37

    .line 859
    :cond_7
    new-instance v1, Ljava/util/ArrayList;

    invoke-direct {v1}, Ljava/util/ArrayList;-><init>()V

    .line 860
    array-length v2, p0

    :goto_d
    if-ge v0, v2, :cond_2a

    aget-object v3, p0, v0

    .line 861
    invoke-static {v3}, Lcom/ur/manager/UrHmaPolicyBridge;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v3

    if-eqz v3, :cond_27

    .line 862
    invoke-virtual {v3, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v4

    if-nez v4, :cond_27

    invoke-static {v1, v3}, Lcom/ur/manager/UrHmaPolicyBridge;->containsPackage(Ljava/util/List;Ljava/lang/String;)Z

    move-result v4

    if-eqz v4, :cond_24

    goto :goto_27

    .line 865
    :cond_24
    invoke-virtual {v1, v3}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    :cond_27
    :goto_27
    add-int/lit8 v0, v0, 0x1

    goto :goto_d

    .line 867
    :cond_2a
    invoke-virtual {v1}, Ljava/util/ArrayList;->size()I

    move-result p0

    new-array p0, p0, [Ljava/lang/String;

    invoke-virtual {v1, p0}, Ljava/util/ArrayList;->toArray([Ljava/lang/Object;)[Ljava/lang/Object;

    move-result-object p0

    check-cast p0, [Ljava/lang/String;

    return-object p0

    .line 857
    :cond_37
    :goto_37
    new-array p0, v0, [Ljava/lang/String;

    return-object p0
.end method

.method public static shouldExecuteSettingsCallAsManager(Ljava/lang/Object;Ljava/lang/String;Ljava/lang/String;)Z
    .registers 4

    const/4 v0, 0x0

    .line 129
    invoke-static {p0, p1, p2, v0}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldExecuteSettingsCallAsManager(Ljava/lang/Object;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Z

    move-result p0

    return p0
.end method

.method public static shouldExecuteSettingsCallAsManager(Ljava/lang/Object;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Z
    .registers 6

    const/4 v0, 0x0

    .line 138
    :try_start_1
    const-string v1, "settings"

    invoke-virtual {v1, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_5c

    invoke-static {p2}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result p1

    if-nez p1, :cond_5c

    invoke-static {p3}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result p1

    if-eqz p1, :cond_16

    goto :goto_5c

    .line 141
    :cond_16
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->packageNameFromIdentity(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object p0

    .line 142
    const-string p1, "com.ur.manager"

    invoke-virtual {p1, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-nez p0, :cond_31

    .line 143
    invoke-static {}, Landroid/os/Binder;->getCallingUid()I

    move-result p0

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->resolvePackagesForUid(I)[Ljava/lang/String;

    move-result-object p0

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isManagerCaller([Ljava/lang/String;)Z

    move-result p0

    if-nez p0, :cond_31

    return v0

    .line 146
    :cond_31
    const-string p0, "PUT_global"

    invoke-virtual {p0, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_4d

    .line 147
    const-string p0, "adb_enabled"

    invoke-virtual {p0, p3}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-nez p0, :cond_4b

    const-string p0, "development_settings_enabled"

    .line 148
    invoke-virtual {p0, p3}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_4a

    goto :goto_4b

    :cond_4a
    return v0

    :cond_4b
    :goto_4b
    const/4 p0, 0x1

    return p0

    .line 150
    :cond_4d
    const-string p0, "PUT_secure"

    invoke-virtual {p0, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_65

    .line 151
    const-string p0, "show_rotation_suggestions"

    invoke-virtual {p0, p3}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0
    :try_end_5b
    .catchall {:try_start_1 .. :try_end_5b} :catchall_5d

    return p0

    :cond_5c
    :goto_5c
    return v0

    :catchall_5d
    move-exception p0

    .line 154
    const-string p1, "UrHmaPolicy"

    const-string p2, "Unable to evaluate manager settings write"

    invoke-static {p1, p2, p0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_65
    return v0
.end method

.method public static shouldHideAccessibility(Ljava/lang/Object;)Z
    .registers 3

    .line 207
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result v0

    const/4 v1, 0x0

    if-eqz v0, :cond_24

    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig()Z

    move-result v0

    if-nez v0, :cond_e

    goto :goto_24

    .line 210
    :cond_e
    invoke-static {}, Landroid/os/Binder;->getCallingUid()I

    move-result v0

    invoke-static {p0, v0}, Lcom/ur/manager/UrHmaPolicyBridge;->getCallingPackages(Ljava/lang/Object;I)[Ljava/lang/String;

    move-result-object p0

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->firstRuleForCallers([Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object p0

    if-eqz p0, :cond_24

    .line 211
    invoke-virtual {p0}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->hidesAccessibility()Z

    move-result p0

    if-eqz p0, :cond_24

    const/4 p0, 0x1

    return p0

    :cond_24
    :goto_24
    return v1
.end method

.method public static shouldHideAccessibilityForUid(I)Z
    .registers 3

    .line 199
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result v0

    const/4 v1, 0x0

    if-eqz v0, :cond_26

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isUidEligible(I)Z

    move-result v0

    if-eqz v0, :cond_26

    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig()Z

    move-result v0

    if-nez v0, :cond_14

    goto :goto_26

    .line 202
    :cond_14
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->getPackagesForUid(I)[Ljava/lang/String;

    move-result-object p0

    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->firstRuleForCallers([Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object p0

    if-eqz p0, :cond_26

    .line 203
    invoke-virtual {p0}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->hidesAccessibility()Z

    move-result p0

    if-eqz p0, :cond_26

    const/4 p0, 0x1

    return p0

    :cond_26
    :goto_26
    return v1
.end method

.method public static shouldHidePackage(Ljava/lang/String;Ljava/lang/String;Z)Z
    .registers 4

    .line 178
    invoke-static {p0}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_8

    const/4 p0, 0x0

    return p0

    .line 181
    :cond_8
    filled-new-array {p0}, [Ljava/lang/String;

    move-result-object p0

    invoke-static {p0, p1, p2}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldHidePackage([Ljava/lang/String;Ljava/lang/String;Z)Z

    move-result p0

    return p0
.end method

.method public static shouldHidePackage([Ljava/lang/String;Ljava/lang/String;Z)Z
    .registers 5

    .line 185
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result v0

    const/4 v1, 0x0

    if-nez v0, :cond_8

    return v1

    .line 188
    :cond_8
    invoke-static {p1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    if-nez v0, :cond_25

    invoke-static {p1}, Lcom/ur/manager/UrHmaPolicyBridge;->isCoreVisiblePackage(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_15

    goto :goto_25

    .line 191
    :cond_15
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->ensureLoaded()Z

    move-result v0

    if-nez v0, :cond_1c

    return v1

    .line 194
    :cond_1c
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->firstRuleForCallers([Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object v0

    .line 195
    invoke-static {v0, p0, p1, p2}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldHidePackageForRule(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;[Ljava/lang/String;Ljava/lang/String;Z)Z

    move-result p0

    return p0

    :cond_25
    :goto_25
    return v1
.end method

.method public static shouldHidePackageForCaller(Ljava/lang/Object;Ljava/lang/String;Z)Z
    .registers 4

    .line 170
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result v0

    if-eqz v0, :cond_16

    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isReadyForExternalConfig()Z

    move-result v0

    if-nez v0, :cond_d

    goto :goto_16

    .line 173
    :cond_d
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->packageNameFromIdentity(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object p0

    .line 174
    invoke-static {p0, p1, p2}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldHidePackage(Ljava/lang/String;Ljava/lang/String;Z)Z

    move-result p0

    return p0

    :cond_16
    :goto_16
    const/4 p0, 0x0

    return p0
.end method

.method private static shouldHidePackageForRule(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;[Ljava/lang/String;Ljava/lang/String;Z)Z
    .registers 7

    const/4 p3, 0x0

    if-eqz p0, :cond_40

    .line 519
    invoke-virtual {p0}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->hasAppListPrivacy()Z

    move-result v0

    if-eqz v0, :cond_40

    .line 520
    invoke-static {p2}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    if-nez v0, :cond_40

    .line 521
    invoke-static {p2}, Lcom/ur/manager/UrHmaPolicyBridge;->isCoreVisiblePackage(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_16

    goto :goto_40

    :cond_16
    if-eqz p1, :cond_28

    .line 525
    array-length v0, p1

    move v1, p3

    :goto_1a
    if-ge v1, v0, :cond_28

    aget-object v2, p1, v1

    .line 526
    invoke-virtual {p2, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-eqz v2, :cond_25

    return p3

    :cond_25
    add-int/lit8 v1, v1, 0x1

    goto :goto_1a

    .line 531
    :cond_28
    iget-object p1, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->extraVisiblePackages:[Ljava/lang/String;

    invoke-static {p1, p2}, Lcom/ur/manager/UrHmaPolicyBridge;->containsPackage([Ljava/lang/String;Ljava/lang/String;)Z

    move-result p1

    if-eqz p1, :cond_31

    return p3

    .line 534
    :cond_31
    iget-object p1, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->extraHiddenPackages:[Ljava/lang/String;

    invoke-static {p1, p2}, Lcom/ur/manager/UrHmaPolicyBridge;->containsPackage([Ljava/lang/String;Ljava/lang/String;)Z

    move-result p1

    if-eqz p1, :cond_3b

    const/4 p0, 0x1

    return p0

    .line 537
    :cond_3b
    invoke-virtual {p0}, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->useWhitelistMode()Z

    move-result p0

    return p0

    :cond_40
    :goto_40
    return p3
.end method

.method public static shouldHidePackageForUid(ILjava/lang/String;Z)Z
    .registers 4

    .line 109
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->isRuntimeEnabled()Z

    move-result v0

    if-eqz v0, :cond_2c

    .line 110
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->isUidEligible(I)Z

    move-result v0

    if-eqz v0, :cond_2c

    .line 111
    invoke-static {p1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    if-nez v0, :cond_2c

    .line 112
    invoke-static {p1}, Lcom/ur/manager/UrHmaPolicyBridge;->isCoreVisiblePackage(Ljava/lang/String;)Z

    move-result v0

    if-nez v0, :cond_2c

    .line 113
    invoke-static {}, Lcom/ur/manager/UrHmaPolicyBridge;->hasLoadedEnabledPolicy()Z

    move-result v0

    if-nez v0, :cond_1f

    goto :goto_2c

    .line 116
    :cond_1f
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->resolvePackagesForUid(I)[Ljava/lang/String;

    move-result-object p0

    .line 117
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->firstRuleForCallersFast([Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;

    move-result-object v0

    .line 118
    invoke-static {v0, p0, p1, p2}, Lcom/ur/manager/UrHmaPolicyBridge;->shouldHidePackageForRule(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;[Ljava/lang/String;Ljava/lang/String;Z)Z

    move-result p0

    return p0

    :cond_2c
    :goto_2c
    const/4 p0, 0x0

    return p0
.end method

.method private static spoofSettingsListCursor(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;Ljava/lang/String;Landroid/database/Cursor;)Landroid/database/Cursor;
    .registers 10

    if-nez p2, :cond_4

    const/4 p0, 0x0

    return-object p0

    .line 408
    :cond_4
    const-string v0, "name"

    invoke-interface {p2, v0}, Landroid/database/Cursor;->getColumnIndex(Ljava/lang/String;)I

    move-result v0

    .line 409
    const-string v1, "value"

    invoke-interface {p2, v1}, Landroid/database/Cursor;->getColumnIndex(Ljava/lang/String;)I

    move-result v1

    if-ltz v0, :cond_47

    if-gez v1, :cond_15

    goto :goto_47

    .line 413
    :cond_15
    invoke-interface {p2}, Landroid/database/Cursor;->getColumnNames()[Ljava/lang/String;

    move-result-object v2

    .line 414
    new-instance v3, Landroid/database/MatrixCursor;

    invoke-direct {v3, v2}, Landroid/database/MatrixCursor;-><init>([Ljava/lang/String;)V

    .line 415
    :goto_1e
    invoke-interface {p2}, Landroid/database/Cursor;->moveToNext()Z

    move-result v4

    if-eqz v4, :cond_46

    .line 416
    array-length v4, v2

    new-array v4, v4, [Ljava/lang/Object;

    const/4 v5, 0x0

    .line 417
    :goto_28
    array-length v6, v2

    if-ge v5, v6, :cond_34

    .line 418
    invoke-interface {p2, v5}, Landroid/database/Cursor;->getString(I)Ljava/lang/String;

    move-result-object v6

    aput-object v6, v4, v5

    add-int/lit8 v5, v5, 0x1

    goto :goto_28

    .line 420
    :cond_34
    invoke-interface {p2, v0}, Landroid/database/Cursor;->getString(I)Ljava/lang/String;

    move-result-object v5

    .line 421
    invoke-static {p0, p1, v5}, Lcom/ur/manager/UrHmaPolicyBridge;->replacementFor(Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;Ljava/lang/String;Ljava/lang/String;)Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;

    move-result-object v5

    if-eqz v5, :cond_42

    .line 423
    iget-object v5, v5, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;->value:Ljava/lang/String;

    aput-object v5, v4, v1

    .line 425
    :cond_42
    invoke-virtual {v3, v4}, Landroid/database/MatrixCursor;->addRow([Ljava/lang/Object;)V

    goto :goto_1e

    :cond_46
    return-object v3

    :cond_47
    :goto_47
    return-object p2
.end method

.method private static stringAt([Ljava/lang/String;I)Ljava/lang/String;
    .registers 3

    if-eqz p0, :cond_a

    if-ltz p1, :cond_a

    .line 840
    array-length v0, p0

    if-ge p1, v0, :cond_a

    aget-object p0, p0, p1

    return-object p0

    :cond_a
    const/4 p0, 0x0

    return-object p0
.end method

.method private static stringsFromBundle(Landroid/os/Bundle;Ljava/lang/String;)[Ljava/lang/String;
    .registers 3

    if-eqz p0, :cond_12

    .line 849
    invoke-static {p1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_9

    goto :goto_12

    .line 852
    :cond_9
    invoke-virtual {p0, p1}, Landroid/os/Bundle;->getStringArray(Ljava/lang/String;)[Ljava/lang/String;

    move-result-object p0

    invoke-static {p0, p1}, Lcom/ur/manager/UrHmaPolicyBridge;->sanitizePackageArray([Ljava/lang/String;Ljava/lang/String;)[Ljava/lang/String;

    move-result-object p0

    return-object p0

    :cond_12
    :goto_12
    const/4 p0, 0x0

    .line 850
    new-array p0, p0, [Ljava/lang/String;

    return-object p0
.end method

.method private static trimToNull(Ljava/lang/String;)Ljava/lang/String;
    .registers 3

    const/4 v0, 0x0

    if-nez p0, :cond_4

    return-object v0

    .line 909
    :cond_4
    invoke-virtual {p0}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object p0

    .line 910
    invoke-virtual {p0}, Ljava/lang/String;->isEmpty()Z

    move-result v1

    if-eqz v1, :cond_f

    return-object v0

    :cond_f
    return-object p0
.end method

.method private static updateCacheLocked(Landroid/os/Bundle;J)V
    .registers 8

    .line 569
    const-string v0, "configVersion"

    const-wide/high16 v1, -0x8000000000000000L

    invoke-virtual {p0, v0, v1, v2}, Landroid/os/Bundle;->getLong(Ljava/lang/String;J)J

    move-result-wide v3

    cmp-long v0, v3, v1

    if-nez v0, :cond_d

    goto :goto_20

    .line 573
    :cond_d
    sget-boolean v0, Lcom/ur/manager/UrHmaPolicyBridge;->sLoaded:Z

    if-eqz v0, :cond_18

    sget-wide v1, Lcom/ur/manager/UrHmaPolicyBridge;->sConfigVersion:J

    cmp-long v1, v3, v1

    if-gez v1, :cond_18

    goto :goto_20

    :cond_18
    if-eqz v0, :cond_21

    .line 576
    sget-wide v0, Lcom/ur/manager/UrHmaPolicyBridge;->sConfigVersion:J

    cmp-long v0, v3, v0

    if-nez v0, :cond_21

    :goto_20
    return-void

    .line 579
    :cond_21
    const-string v0, "hmaRulePackages"

    invoke-virtual {p0, v0}, Landroid/os/Bundle;->getStringArray(Ljava/lang/String;)[Ljava/lang/String;

    move-result-object v0

    .line 580
    const-string v1, "hmaRuleFlags"

    invoke-virtual {p0, v1}, Landroid/os/Bundle;->getIntArray(Ljava/lang/String;)[I

    move-result-object v1

    if-eqz v0, :cond_36

    if-eqz v1, :cond_36

    .line 583
    invoke-static {p0, v0, v1}, Lcom/ur/manager/UrHmaPolicyBridge;->rulesFromCompiledSnapshot(Landroid/os/Bundle;[Ljava/lang/String;[I)Ljava/util/LinkedHashMap;

    move-result-object v0

    goto :goto_3a

    .line 584
    :cond_36
    invoke-static {p0}, Lcom/ur/manager/UrHmaPolicyBridge;->rulesFromLegacySnapshot(Landroid/os/Bundle;)Ljava/util/LinkedHashMap;

    move-result-object v0

    .line 585
    :goto_3a
    sget-object v1, Lcom/ur/manager/UrHmaPolicyBridge;->RULES:Ljava/util/LinkedHashMap;

    invoke-virtual {v1}, Ljava/util/LinkedHashMap;->clear()V

    .line 586
    invoke-virtual {v1, v0}, Ljava/util/LinkedHashMap;->putAll(Ljava/util/Map;)V

    .line 587
    const-string v0, "hmaEnabled"

    const/4 v2, 0x0

    invoke-virtual {p0, v0, v2}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z

    move-result p0

    sput-boolean p0, Lcom/ur/manager/UrHmaPolicyBridge;->sHmaEnabled:Z

    .line 588
    sput-wide v3, Lcom/ur/manager/UrHmaPolicyBridge;->sConfigVersion:J

    const-wide/16 v2, 0x0

    .line 589
    sput-wide v2, Lcom/ur/manager/UrHmaPolicyBridge;->sLastFailureUptime:J

    const/4 p0, 0x1

    .line 590
    sput-boolean p0, Lcom/ur/manager/UrHmaPolicyBridge;->sLoaded:Z

    .line 591
    new-instance p0, Ljava/lang/StringBuilder;

    const-string v0, "Applied HMA policy enabled="

    invoke-direct {p0, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    sget-boolean v0, Lcom/ur/manager/UrHmaPolicyBridge;->sHmaEnabled:Z

    invoke-virtual {p0, v0}, Ljava/lang/StringBuilder;->append(Z)Ljava/lang/StringBuilder;

    const-string v0, " rules="

    invoke-virtual {p0, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/util/LinkedHashMap;->size()I

    move-result v0

    invoke-virtual {p0, v0}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v0, " uptime="

    invoke-virtual {p0, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p0, p1, p2}, Ljava/lang/StringBuilder;->append(J)Ljava/lang/StringBuilder;

    invoke-virtual {p0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    const-string p1, "UrHmaPolicy"

    invoke-static {p1, p0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    return-void
.end method
