.class public final Lcom/ur/manager/UrInstrumentationHook;
.super Ljava/lang/Object;
.source "UrInstrumentationHook.java"


# static fields
.field private static final AUTHORITY:Ljava/lang/String; = "com.ur.manager.spoof"

.field private static final CONFIG_LOCK:Ljava/lang/Object;

.field private static final DEFAULT_PLAYSTORE_PROPS:Ljava/util/LinkedHashMap;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation
.end field

.field private static final EXTRA_CONFIG_VERSION:Ljava/lang/String; = "configVersion"

.field private static final EXTRA_GAMES_ENABLED:Ljava/lang/String; = "gamesEnabled"

.field private static final EXTRA_GAMES_PROPS_BY_PACKAGE:Ljava/lang/String; = "gamesPropsByPackage"

.field private static final EXTRA_MESSENGER_ENABLED:Ljava/lang/String; = "messengerEnabled"

.field private static final EXTRA_PHOTOS_ENABLED:Ljava/lang/String; = "photosEnabled"

.field private static final EXTRA_PLAYSTORE_ENABLED:Ljava/lang/String; = "playstoreEnabled"

.field private static final EXTRA_PLAYSTORE_PROPS:Ljava/lang/String; = "playstoreProps"

.field private static final MESSENGER_PROPS:Ljava/util/LinkedHashMap;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation
.end field

.field private static final METHOD_GET_SPOOF_SNAPSHOT:Ljava/lang/String; = "get_spoof_snapshot"

.field private static final PACKAGE_MESSENGER:Ljava/lang/String; = "com.facebook.orca"

.field private static final PACKAGE_PHOTOS:Ljava/lang/String; = "com.google.android.apps.photos"

.field private static final PACKAGE_PLAYSTORE:Ljava/lang/String; = "com.android.vending"

.field private static final PHOTOS_PROPS:Ljava/util/LinkedHashMap;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation
.end field

.field private static final PLAYSTORE_PROP_KEYS:[Ljava/lang/String;

.field private static final TAG:Ljava/lang/String; = "UrInstrumentation"

.field private static sCachedConfigVersion:J

.field private static sGamesEnabled:Z

.field private static final sGamesPropsByPackage:Ljava/util/LinkedHashMap;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;>;"
        }
    .end annotation
.end field

.field private static sHasLoadedConfig:Z

.field private static sMessengerEnabled:Z

.field private static sPhotosEnabled:Z

.field private static sPlaystoreEnabled:Z

.field private static final sPlaystoreProps:Ljava/util/LinkedHashMap;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation
.end field


# direct methods
.method static constructor <clinit>()V
    .registers 21

    .line 29
    const-string v8, "TYPE"

    const-string v9, "SECURITY_PATCH"

    const-string v0, "BRAND"

    const-string v1, "MANUFACTURER"

    const-string v2, "DEVICE"

    const-string v3, "PRODUCT"

    const-string v4, "MODEL"

    const-string v5, "FINGERPRINT"

    const-string v6, "ID"

    const-string v7, "TAGS"

    filled-new-array/range {v0 .. v9}, [Ljava/lang/String;

    move-result-object v0

    sput-object v0, Lcom/ur/manager/UrInstrumentationHook;->PLAYSTORE_PROP_KEYS:[Ljava/lang/String;

    .line 41
    new-instance v0, Ljava/lang/Object;

    invoke-direct {v0}, Ljava/lang/Object;-><init>()V

    sput-object v0, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    .line 42
    const-string v19, "SECURITY_PATCH"

    const-string v20, "2024-09-05"

    const-string v1, "BRAND"

    const-string v2, "google"

    const-string v3, "MANUFACTURER"

    const-string v4, "Google"

    const-string v5, "DEVICE"

    const-string v6, "komodo"

    const-string v7, "PRODUCT"

    const-string v8, "komodo"

    const-string v9, "MODEL"

    const-string v10, "Pixel 9 Pro XL"

    const-string v11, "FINGERPRINT"

    const-string v12, "google/komodo/komodo:14/AD1A.240905.004/12196292:user/release-keys"

    const-string v13, "ID"

    const-string v14, "AD1A.240905.004"

    const-string v15, "TAGS"

    const-string v16, "release-keys"

    const-string v17, "TYPE"

    const-string v18, "user"

    filled-new-array/range {v1 .. v20}, [Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lcom/ur/manager/UrInstrumentationHook;->createProps([Ljava/lang/String;)Ljava/util/LinkedHashMap;

    move-result-object v0

    sput-object v0, Lcom/ur/manager/UrInstrumentationHook;->DEFAULT_PLAYSTORE_PROPS:Ljava/util/LinkedHashMap;

    .line 54
    const-string v11, "FINGERPRINT"

    const-string v12, "samsung/e3q/e3q:14/UP1A.231005.007/S928BXXS3AXI7:user/release-keys"

    const-string v1, "BRAND"

    const-string v2, "samsung"

    const-string v3, "MANUFACTURER"

    const-string v4, "samsung"

    const-string v5, "DEVICE"

    const-string v6, "e3q"

    const-string v7, "PRODUCT"

    const-string v8, "e3q"

    const-string v9, "MODEL"

    const-string v10, "SM-S928B"

    filled-new-array/range {v1 .. v12}, [Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lcom/ur/manager/UrInstrumentationHook;->createProps([Ljava/lang/String;)Ljava/util/LinkedHashMap;

    move-result-object v0

    sput-object v0, Lcom/ur/manager/UrInstrumentationHook;->MESSENGER_PROPS:Ljava/util/LinkedHashMap;

    .line 62
    const-string v11, "FINGERPRINT"

    const-string v12, "google/marlin/marlin:10/QP1A.191005.007.A3/5972272:user/release-keys"

    const-string v1, "BRAND"

    const-string v2, "google"

    const-string v3, "MANUFACTURER"

    const-string v4, "Google"

    const-string v5, "DEVICE"

    const-string v6, "marlin"

    const-string v7, "PRODUCT"

    const-string v8, "marlin"

    const-string v9, "MODEL"

    const-string v10, "Pixel XL"

    filled-new-array/range {v1 .. v12}, [Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lcom/ur/manager/UrInstrumentationHook;->createProps([Ljava/lang/String;)Ljava/util/LinkedHashMap;

    move-result-object v0

    sput-object v0, Lcom/ur/manager/UrInstrumentationHook;->PHOTOS_PROPS:Ljava/util/LinkedHashMap;

    const-wide/high16 v0, -0x8000000000000000L

    .line 71
    sput-wide v0, Lcom/ur/manager/UrInstrumentationHook;->sCachedConfigVersion:J

    .line 76
    new-instance v0, Ljava/util/LinkedHashMap;

    invoke-direct {v0}, Ljava/util/LinkedHashMap;-><init>()V

    sput-object v0, Lcom/ur/manager/UrInstrumentationHook;->sPlaystoreProps:Ljava/util/LinkedHashMap;

    .line 77
    new-instance v0, Ljava/util/LinkedHashMap;

    invoke-direct {v0}, Ljava/util/LinkedHashMap;-><init>()V

    sput-object v0, Lcom/ur/manager/UrInstrumentationHook;->sGamesPropsByPackage:Ljava/util/LinkedHashMap;

    return-void
.end method

.method private constructor <init>()V
    .registers 1

    .line 80
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method private static applyProps(Ljava/util/Map;)V
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/util/Map<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;)V"
        }
    .end annotation

    if-eqz p0, :cond_2d

    .line 321
    invoke-interface {p0}, Ljava/util/Map;->isEmpty()Z

    move-result v0

    if-eqz v0, :cond_9

    goto :goto_2d

    .line 324
    :cond_9
    invoke-interface {p0}, Ljava/util/Map;->entrySet()Ljava/util/Set;

    move-result-object p0

    invoke-interface {p0}, Ljava/util/Set;->iterator()Ljava/util/Iterator;

    move-result-object p0

    :goto_11
    invoke-interface {p0}, Ljava/util/Iterator;->hasNext()Z

    move-result v0

    if-eqz v0, :cond_2d

    invoke-interface {p0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/util/Map$Entry;

    .line 325
    invoke-interface {v0}, Ljava/util/Map$Entry;->getKey()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Ljava/lang/String;

    invoke-interface {v0}, Ljava/util/Map$Entry;->getValue()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/lang/String;

    invoke-static {v1, v0}, Lcom/ur/manager/UrInstrumentationHook;->setPropValue(Ljava/lang/String;Ljava/lang/String;)V

    goto :goto_11

    :cond_2d
    :goto_2d
    return-void
.end method

.method private static varargs createProps([Ljava/lang/String;)Ljava/util/LinkedHashMap;
    .registers 5
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "([",
            "Ljava/lang/String;",
            ")",
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation

    .line 313
    new-instance v0, Ljava/util/LinkedHashMap;

    invoke-direct {v0}, Ljava/util/LinkedHashMap;-><init>()V

    const/4 v1, 0x0

    :goto_6
    add-int/lit8 v2, v1, 0x1

    .line 314
    array-length v3, p0

    if-ge v2, v3, :cond_15

    .line 315
    aget-object v3, p0, v1

    aget-object v2, p0, v2

    invoke-virtual {v0, v3, v2}, Ljava/util/LinkedHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    add-int/lit8 v1, v1, 0x2

    goto :goto_6

    :cond_15
    return-object v0
.end method

.method private static currentApplicationContext()Landroid/content/Context;
    .registers 4

    const/4 v0, 0x0

    .line 270
    :try_start_1
    const-string v1, "android.app.ActivityThread"

    invoke-static {v1}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v1

    .line 271
    const-string v2, "currentApplication"

    const/4 v3, 0x0

    new-array v3, v3, [Ljava/lang/Class;

    invoke-virtual {v1, v2, v0}, Ljava/lang/Class;->getDeclaredMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v1

    .line 272
    invoke-virtual {v1, v0, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    .line 273
    instance-of v2, v1, Landroid/content/Context;

    if-eqz v2, :cond_1b

    check-cast v1, Landroid/content/Context;
    :try_end_1a
    .catchall {:try_start_1 .. :try_end_1a} :catchall_1b

    return-object v1

    :catchall_1b
    :cond_1b
    return-object v0
.end method

.method private static ensureConfigLoaded(Landroid/content/Context;)V
    .registers 6

    .line 133
    invoke-static {p0}, Lcom/ur/manager/UrInstrumentationHook;->shouldTrySnapshot(Landroid/content/Context;)Z

    move-result v0

    if-eqz v0, :cond_29

    .line 134
    invoke-static {p0}, Lcom/ur/manager/UrInstrumentationHook;->fetchSnapshot(Landroid/content/Context;)Landroid/os/Bundle;

    move-result-object p0

    if-eqz p0, :cond_29

    .line 136
    const-string v0, "configVersion"

    const-wide/high16 v1, -0x8000000000000000L

    invoke-virtual {p0, v0, v1, v2}, Landroid/os/Bundle;->getLong(Ljava/lang/String;J)J

    move-result-wide v0

    .line 137
    sget-object v2, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    monitor-enter v2

    .line 138
    :try_start_17
    sget-boolean v3, Lcom/ur/manager/UrInstrumentationHook;->sHasLoadedConfig:Z

    if-eqz v3, :cond_21

    sget-wide v3, Lcom/ur/manager/UrInstrumentationHook;->sCachedConfigVersion:J

    cmp-long v3, v0, v3

    if-eqz v3, :cond_24

    .line 139
    :cond_21
    invoke-static {p0, v0, v1}, Lcom/ur/manager/UrInstrumentationHook;->updateCacheFromBundleLocked(Landroid/os/Bundle;J)V

    .line 141
    :cond_24
    monitor-exit v2

    return-void

    :catchall_26
    move-exception p0

    monitor-exit v2
    :try_end_28
    .catchall {:try_start_17 .. :try_end_28} :catchall_26

    throw p0

    .line 145
    :cond_29
    sget-object p0, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    monitor-enter p0

    .line 146
    :try_start_2c
    sget-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sHasLoadedConfig:Z

    if-nez v0, :cond_33

    .line 147
    invoke-static {}, Lcom/ur/manager/UrInstrumentationHook;->loadFallbackConfigLocked()V

    .line 149
    :cond_33
    monitor-exit p0

    return-void

    :catchall_35
    move-exception v0

    monitor-exit p0
    :try_end_37
    .catchall {:try_start_2c .. :try_end_37} :catchall_35

    throw v0
.end method

.method private static fetchSnapshot(Landroid/content/Context;)Landroid/os/Bundle;
    .registers 4

    const/4 v0, 0x0

    .line 166
    :try_start_1
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object p0

    const-string v1, "content://com.ur.manager.spoof"

    .line 167
    invoke-static {v1}, Landroid/net/Uri;->parse(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v1

    const-string v2, "get_spoof_snapshot"

    .line 166
    invoke-virtual {p0, v1, v2, v0, v0}, Landroid/content/ContentResolver;->call(Landroid/net/Uri;Ljava/lang/String;Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;

    move-result-object p0
    :try_end_11
    .catch Ljava/lang/IllegalArgumentException; {:try_start_1 .. :try_end_11} :catch_1a
    .catch Ljava/lang/IllegalStateException; {:try_start_1 .. :try_end_11} :catch_1a
    .catchall {:try_start_1 .. :try_end_11} :catchall_12

    return-object p0

    :catchall_12
    move-exception p0

    .line 177
    const-string v1, "UrInstrumentation"

    const-string v2, "Unable to read spoof snapshot from manager"

    invoke-static {v1, v2, p0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :catch_1a
    return-object v0
.end method

.method private static getGameProps(Ljava/lang/String;)Ljava/util/LinkedHashMap;
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/lang/String;",
            ")",
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation

    .line 292
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 293
    :try_start_3
    sget-object v1, Lcom/ur/manager/UrInstrumentationHook;->sGamesPropsByPackage:Ljava/util/LinkedHashMap;

    invoke-virtual {v1, p0}, Ljava/util/LinkedHashMap;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/util/LinkedHashMap;

    if-nez p0, :cond_13

    .line 294
    new-instance p0, Ljava/util/LinkedHashMap;

    invoke-direct {p0}, Ljava/util/LinkedHashMap;-><init>()V

    goto :goto_19

    :cond_13
    new-instance v1, Ljava/util/LinkedHashMap;

    invoke-direct {v1, p0}, Ljava/util/LinkedHashMap;-><init>(Ljava/util/Map;)V

    move-object p0, v1

    :goto_19
    monitor-exit v0

    return-object p0

    :catchall_1b
    move-exception p0

    .line 295
    monitor-exit v0
    :try_end_1d
    .catchall {:try_start_3 .. :try_end_1d} :catchall_1b

    throw p0
.end method

.method private static getPlaystoreProps()Ljava/util/LinkedHashMap;
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()",
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation

    .line 286
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 287
    :try_start_3
    new-instance v1, Ljava/util/LinkedHashMap;

    sget-object v2, Lcom/ur/manager/UrInstrumentationHook;->sPlaystoreProps:Ljava/util/LinkedHashMap;

    invoke-direct {v1, v2}, Ljava/util/LinkedHashMap;-><init>(Ljava/util/Map;)V

    monitor-exit v0

    return-object v1

    :catchall_c
    move-exception v1

    .line 288
    monitor-exit v0
    :try_end_e
    .catchall {:try_start_3 .. :try_end_e} :catchall_c

    throw v1
.end method

.method private static isDirectTargetPackage(Ljava/lang/String;)Z
    .registers 2

    .line 357
    const-string v0, "com.android.vending"

    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_1b

    const-string v0, "com.facebook.orca"

    .line 358
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-nez v0, :cond_1b

    const-string v0, "com.google.android.apps.photos"

    .line 359
    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_19

    goto :goto_1b

    :cond_19
    const/4 p0, 0x0

    return p0

    :cond_1b
    :goto_1b
    const/4 p0, 0x1

    return p0
.end method

.method private static isGamesEnabled()Z
    .registers 2

    .line 280
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 281
    :try_start_3
    sget-boolean v1, Lcom/ur/manager/UrInstrumentationHook;->sGamesEnabled:Z

    monitor-exit v0

    return v1

    :catchall_7
    move-exception v1

    .line 282
    monitor-exit v0
    :try_end_9
    .catchall {:try_start_3 .. :try_end_9} :catchall_7

    throw v1
.end method

.method private static isMessengerEnabled()Z
    .registers 2

    .line 239
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 240
    :try_start_3
    sget-boolean v1, Lcom/ur/manager/UrInstrumentationHook;->sMessengerEnabled:Z

    monitor-exit v0

    return v1

    :catchall_7
    move-exception v1

    .line 241
    monitor-exit v0
    :try_end_9
    .catchall {:try_start_3 .. :try_end_9} :catchall_7

    throw v1
.end method

.method private static isPhotosEnabled()Z
    .registers 2

    .line 245
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 246
    :try_start_3
    sget-boolean v1, Lcom/ur/manager/UrInstrumentationHook;->sPhotosEnabled:Z

    monitor-exit v0

    return v1

    :catchall_7
    move-exception v1

    .line 247
    monitor-exit v0
    :try_end_9
    .catchall {:try_start_3 .. :try_end_9} :catchall_7

    throw v1
.end method

.method public static isPhotosEnabledForCurrentProcess()Z
    .registers 2

    .line 252
    :try_start_0
    invoke-static {}, Lcom/ur/manager/UrInstrumentationHook;->currentApplicationContext()Landroid/content/Context;

    move-result-object v0

    if-eqz v0, :cond_a

    .line 254
    invoke-static {v0}, Lcom/ur/manager/UrInstrumentationHook;->ensureConfigLoaded(Landroid/content/Context;)V

    goto :goto_15

    .line 256
    :cond_a
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    monitor-enter v0
    :try_end_d
    .catchall {:try_start_0 .. :try_end_d} :catchall_1d

    .line 257
    :try_start_d
    sget-boolean v1, Lcom/ur/manager/UrInstrumentationHook;->sHasLoadedConfig:Z

    if-nez v1, :cond_14

    .line 258
    invoke-static {}, Lcom/ur/manager/UrInstrumentationHook;->loadFallbackConfigLocked()V

    .line 260
    :cond_14
    monitor-exit v0
    :try_end_15
    .catchall {:try_start_d .. :try_end_15} :catchall_1a

    .line 262
    :goto_15
    :try_start_15
    invoke-static {}, Lcom/ur/manager/UrInstrumentationHook;->isPhotosEnabled()Z

    move-result v0
    :try_end_19
    .catchall {:try_start_15 .. :try_end_19} :catchall_1d

    return v0

    :catchall_1a
    move-exception v1

    .line 260
    :try_start_1b
    monitor-exit v0
    :try_end_1c
    .catchall {:try_start_1b .. :try_end_1c} :catchall_1a

    :try_start_1c
    throw v1
    :try_end_1d
    .catchall {:try_start_1c .. :try_end_1d} :catchall_1d

    :catchall_1d
    const/4 v0, 0x0

    return v0
.end method

.method private static isPlaystoreEnabled()Z
    .registers 2

    .line 233
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->CONFIG_LOCK:Ljava/lang/Object;

    monitor-enter v0

    .line 234
    :try_start_3
    sget-boolean v1, Lcom/ur/manager/UrInstrumentationHook;->sPlaystoreEnabled:Z

    monitor-exit v0

    return v1

    :catchall_7
    move-exception v1

    .line 235
    monitor-exit v0
    :try_end_9
    .catchall {:try_start_3 .. :try_end_9} :catchall_7

    throw v1
.end method

.method private static loadFallbackConfigLocked()V
    .registers 2

    const/4 v0, 0x0

    .line 221
    sput-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sPlaystoreEnabled:Z

    .line 222
    sput-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sMessengerEnabled:Z

    .line 223
    sput-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sPhotosEnabled:Z

    .line 224
    sput-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sGamesEnabled:Z

    .line 225
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->sPlaystoreProps:Ljava/util/LinkedHashMap;

    invoke-virtual {v0}, Ljava/util/LinkedHashMap;->clear()V

    .line 226
    sget-object v1, Lcom/ur/manager/UrInstrumentationHook;->DEFAULT_PLAYSTORE_PROPS:Ljava/util/LinkedHashMap;

    invoke-virtual {v0, v1}, Ljava/util/LinkedHashMap;->putAll(Ljava/util/Map;)V

    .line 227
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->sGamesPropsByPackage:Ljava/util/LinkedHashMap;

    invoke-virtual {v0}, Ljava/util/LinkedHashMap;->clear()V

    const-wide v0, -0x7fffffffffffffffL  # -4.9E-324

    .line 228
    sput-wide v0, Lcom/ur/manager/UrInstrumentationHook;->sCachedConfigVersion:J

    const/4 v0, 0x1

    .line 229
    sput-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sHasLoadedConfig:Z

    return-void
.end method

.method public static onApplicationAttached(Landroid/content/Context;)V
    .registers 9

    .line 84
    const-string v0, "UrInstrumentation"

    .line 0
    const-string v1, "Applied game spoof for "

    const-string v2, "Applied Photos spoof for "

    const-string v3, "Applied Messenger spoof for "

    const-string v4, "Applied Play Store spoof for "

    if-nez p0, :cond_e

    goto/16 :goto_c7

    .line 87
    :cond_e
    invoke-static {p0}, Lcom/ur/manager/UrInstrumentationHook;->safePackageName(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v5

    .line 88
    invoke-static {v5}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v6

    if-eqz v6, :cond_1a

    goto/16 :goto_c7

    .line 91
    :cond_1a
    invoke-static {v5}, Lcom/ur/manager/UrInstrumentationHook;->isDirectTargetPackage(Ljava/lang/String;)Z

    move-result v6

    .line 92
    invoke-static {p0}, Lcom/ur/manager/UrInstrumentationHook;->shouldAttemptGameLookup(Landroid/content/Context;)Z

    move-result v7

    if-nez v6, :cond_28

    if-nez v7, :cond_28

    goto/16 :goto_c7

    .line 97
    :cond_28
    :try_start_28
    invoke-static {p0}, Lcom/ur/manager/UrInstrumentationHook;->ensureConfigLoaded(Landroid/content/Context;)V

    .line 98
    const-string p0, "com.android.vending"

    invoke-virtual {p0, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_50

    .line 99
    invoke-static {}, Lcom/ur/manager/UrInstrumentationHook;->isPlaystoreEnabled()Z

    move-result p0

    if-eqz p0, :cond_c7

    .line 100
    invoke-static {}, Lcom/ur/manager/UrInstrumentationHook;->getPlaystoreProps()Ljava/util/LinkedHashMap;

    move-result-object p0

    invoke-static {p0}, Lcom/ur/manager/UrInstrumentationHook;->applyProps(Ljava/util/Map;)V

    .line 101
    new-instance p0, Ljava/lang/StringBuilder;

    invoke-direct {p0, v4}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p0, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v0, p0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    return-void

    .line 105
    :cond_50
    const-string p0, "com.facebook.orca"

    invoke-virtual {p0, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_73

    .line 106
    invoke-static {}, Lcom/ur/manager/UrInstrumentationHook;->isMessengerEnabled()Z

    move-result p0

    if-eqz p0, :cond_c7

    .line 107
    sget-object p0, Lcom/ur/manager/UrInstrumentationHook;->MESSENGER_PROPS:Ljava/util/LinkedHashMap;

    invoke-static {p0}, Lcom/ur/manager/UrInstrumentationHook;->applyProps(Ljava/util/Map;)V

    .line 108
    new-instance p0, Ljava/lang/StringBuilder;

    invoke-direct {p0, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p0, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v0, p0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    return-void

    .line 112
    :cond_73
    const-string p0, "com.google.android.apps.photos"

    invoke-virtual {p0, v5}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_96

    .line 113
    invoke-static {}, Lcom/ur/manager/UrInstrumentationHook;->isPhotosEnabled()Z

    move-result p0

    if-eqz p0, :cond_c7

    .line 114
    sget-object p0, Lcom/ur/manager/UrInstrumentationHook;->PHOTOS_PROPS:Ljava/util/LinkedHashMap;

    invoke-static {p0}, Lcom/ur/manager/UrInstrumentationHook;->applyProps(Ljava/util/Map;)V

    .line 115
    new-instance p0, Ljava/lang/StringBuilder;

    invoke-direct {p0, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p0, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v0, p0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    return-void

    :cond_96
    if-eqz v7, :cond_c7

    .line 119
    invoke-static {}, Lcom/ur/manager/UrInstrumentationHook;->isGamesEnabled()Z

    move-result p0

    if-nez p0, :cond_9f

    goto :goto_c7

    .line 122
    :cond_9f
    invoke-static {v5}, Lcom/ur/manager/UrInstrumentationHook;->getGameProps(Ljava/lang/String;)Ljava/util/LinkedHashMap;

    move-result-object p0

    .line 123
    invoke-virtual {p0}, Ljava/util/LinkedHashMap;->isEmpty()Z

    move-result v2

    if-nez v2, :cond_c7

    .line 124
    invoke-static {p0}, Lcom/ur/manager/UrInstrumentationHook;->applyProps(Ljava/util/Map;)V

    .line 125
    new-instance v2, Ljava/lang/StringBuilder;

    invoke-direct {v2, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v2, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v1, " with "

    invoke-virtual {v2, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p0}, Ljava/util/LinkedHashMap;->keySet()Ljava/util/Set;

    move-result-object p0

    invoke-virtual {v2, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/Object;)Ljava/lang/StringBuilder;

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v0, p0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I
    :try_end_c7
    .catchall {:try_start_28 .. :try_end_c7} :catchall_c8

    :cond_c7
    :goto_c7
    return-void

    :catchall_c8
    move-exception p0

    .line 128
    new-instance v1, Ljava/lang/StringBuilder;

    const-string v2, "Failed to apply spoof props for "

    invoke-direct {v1, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v1

    invoke-static {v0, v1, p0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-void
.end method

.method private static propsFromBundle(Landroid/os/Bundle;)Ljava/util/LinkedHashMap;
    .registers 7
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/os/Bundle;",
            ")",
            "Ljava/util/LinkedHashMap<",
            "Ljava/lang/String;",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation

    .line 299
    new-instance v0, Ljava/util/LinkedHashMap;

    invoke-direct {v0}, Ljava/util/LinkedHashMap;-><init>()V

    if-nez p0, :cond_8

    goto :goto_20

    .line 303
    :cond_8
    sget-object v1, Lcom/ur/manager/UrInstrumentationHook;->PLAYSTORE_PROP_KEYS:[Ljava/lang/String;

    array-length v2, v1

    const/4 v3, 0x0

    :goto_c
    if-ge v3, v2, :cond_20

    aget-object v4, v1, v3

    .line 304
    invoke-virtual {p0, v4}, Landroid/os/Bundle;->getString(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v5

    invoke-static {v5}, Lcom/ur/manager/UrInstrumentationHook;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v5

    if-eqz v5, :cond_1d

    .line 306
    invoke-virtual {v0, v4, v5}, Ljava/util/LinkedHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    :cond_1d
    add-int/lit8 v3, v3, 0x1

    goto :goto_c

    :cond_20
    :goto_20
    return-object v0
.end method

.method private static readBooleanProperty(Ljava/lang/String;Z)Z
    .registers 7

    .line 348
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

    .line 349
    invoke-virtual {v0, v1, v2}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v0

    .line 350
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

.method private static safePackageName(Landroid/content/Context;)Ljava/lang/String;
    .registers 1

    .line 377
    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object p0
    :try_end_4
    .catchall {:try_start_0 .. :try_end_4} :catchall_5

    return-object p0

    :catchall_5
    const/4 p0, 0x0

    return-object p0
.end method

.method private static setPropValue(Ljava/lang/String;Ljava/lang/String;)V
    .registers 4

    .line 330
    invoke-static {p0}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v0

    if-nez v0, :cond_36

    if-nez p1, :cond_9

    goto :goto_36

    .line 334
    :cond_9
    :try_start_9
    const-class v0, Landroid/os/Build;

    .line 335
    const-string v1, "SECURITY_PATCH"

    invoke-virtual {v1, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_15

    .line 336
    const-class v0, Landroid/os/Build$VERSION;

    .line 338
    :cond_15
    invoke-virtual {v0, p0}, Ljava/lang/Class;->getDeclaredField(Ljava/lang/String;)Ljava/lang/reflect/Field;

    move-result-object v0

    const/4 v1, 0x1

    .line 339
    invoke-virtual {v0, v1}, Ljava/lang/reflect/Field;->setAccessible(Z)V

    const/4 v1, 0x0

    .line 340
    invoke-virtual {v0, v1, p1}, Ljava/lang/reflect/Field;->set(Ljava/lang/Object;Ljava/lang/Object;)V
    :try_end_21
    .catchall {:try_start_9 .. :try_end_21} :catchall_22

    return-void

    :catchall_22
    move-exception p1

    .line 342
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "Unable to set prop "

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    const-string v0, "UrInstrumentation"

    invoke-static {v0, p0, p1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_36
    :goto_36
    return-void
.end method

.method private static shouldAttemptGameLookup(Landroid/content/Context;)Z
    .registers 2

    const/4 v0, 0x0

    .line 364
    :try_start_1
    invoke-virtual {p0}, Landroid/content/Context;->getApplicationInfo()Landroid/content/pm/ApplicationInfo;

    move-result-object p0

    if-eqz p0, :cond_e

    .line 365
    iget p0, p0, Landroid/content/pm/ApplicationInfo;->flags:I
    :try_end_9
    .catchall {:try_start_1 .. :try_end_9} :catchall_10

    and-int/lit16 p0, p0, 0x81

    if-eqz p0, :cond_e

    return v0

    :cond_e
    const/4 p0, 0x1

    return p0

    :catchall_10
    return v0
.end method

.method private static shouldTrySnapshot(Landroid/content/Context;)Z
    .registers 3

    .line 153
    const-string v0, "sys.boot_completed"

    const/4 v1, 0x0

    invoke-static {v0, v1}, Lcom/ur/manager/UrInstrumentationHook;->readBooleanProperty(Ljava/lang/String;Z)Z

    move-result v0

    if-nez v0, :cond_12

    const-string v0, "dev.bootcomplete"

    .line 154
    invoke-static {v0, v1}, Lcom/ur/manager/UrInstrumentationHook;->readBooleanProperty(Ljava/lang/String;Z)Z

    move-result v0

    if-nez v0, :cond_12

    return v1

    .line 158
    :cond_12
    :try_start_12
    invoke-virtual {p0}, Landroid/content/Context;->getPackageManager()Landroid/content/pm/PackageManager;

    move-result-object p0

    const-string v0, "com.ur.manager.spoof"

    invoke-virtual {p0, v0, v1}, Landroid/content/pm/PackageManager;->resolveContentProvider(Ljava/lang/String;I)Landroid/content/pm/ProviderInfo;

    move-result-object p0
    :try_end_1c
    .catchall {:try_start_12 .. :try_end_1c} :catchall_20

    if-eqz p0, :cond_20

    const/4 p0, 0x1

    return p0

    :catchall_20
    :cond_20
    return v1
.end method

.method private static trimToNull(Ljava/lang/String;)Ljava/lang/String;
    .registers 3

    const/4 v0, 0x0

    if-nez p0, :cond_4

    return-object v0

    .line 387
    :cond_4
    invoke-virtual {p0}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object p0

    .line 388
    invoke-virtual {p0}, Ljava/lang/String;->isEmpty()Z

    move-result v1

    if-eqz v1, :cond_f

    return-object v0

    :cond_f
    return-object p0
.end method

.method private static updateCacheFromBundleLocked(Landroid/os/Bundle;J)V
    .registers 10

    .line 183
    const-string v0, "playstoreEnabled"

    const/4 v1, 0x0

    invoke-virtual {p0, v0, v1}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z

    move-result v0

    sput-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sPlaystoreEnabled:Z

    .line 184
    const-string v0, "messengerEnabled"

    invoke-virtual {p0, v0, v1}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z

    move-result v0

    sput-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sMessengerEnabled:Z

    .line 185
    const-string v0, "photosEnabled"

    invoke-virtual {p0, v0, v1}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z

    move-result v0

    sput-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sPhotosEnabled:Z

    .line 186
    const-string v0, "gamesEnabled"

    invoke-virtual {p0, v0, v1}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z

    move-result v0

    sput-boolean v0, Lcom/ur/manager/UrInstrumentationHook;->sGamesEnabled:Z

    .line 188
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->sPlaystoreProps:Ljava/util/LinkedHashMap;

    invoke-virtual {v0}, Ljava/util/LinkedHashMap;->clear()V

    .line 189
    const-string v0, "playstoreProps"

    invoke-virtual {p0, v0}, Landroid/os/Bundle;->getBundle(Ljava/lang/String;)Landroid/os/Bundle;

    move-result-object v0

    if-eqz v0, :cond_47

    .line 191
    sget-object v2, Lcom/ur/manager/UrInstrumentationHook;->PLAYSTORE_PROP_KEYS:[Ljava/lang/String;

    array-length v3, v2

    :goto_31
    if-ge v1, v3, :cond_47

    aget-object v4, v2, v1

    .line 192
    invoke-virtual {v0, v4}, Landroid/os/Bundle;->getString(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v5

    invoke-static {v5}, Lcom/ur/manager/UrInstrumentationHook;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v5

    if-eqz v5, :cond_44

    .line 194
    sget-object v6, Lcom/ur/manager/UrInstrumentationHook;->sPlaystoreProps:Ljava/util/LinkedHashMap;

    invoke-virtual {v6, v4, v5}, Ljava/util/LinkedHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    :cond_44
    add-int/lit8 v1, v1, 0x1

    goto :goto_31

    .line 198
    :cond_47
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->sPlaystoreProps:Ljava/util/LinkedHashMap;

    invoke-virtual {v0}, Ljava/util/LinkedHashMap;->isEmpty()Z

    move-result v1

    if-eqz v1, :cond_54

    .line 199
    sget-object v1, Lcom/ur/manager/UrInstrumentationHook;->DEFAULT_PLAYSTORE_PROPS:Ljava/util/LinkedHashMap;

    invoke-virtual {v0, v1}, Ljava/util/LinkedHashMap;->putAll(Ljava/util/Map;)V

    .line 202
    :cond_54
    sget-object v0, Lcom/ur/manager/UrInstrumentationHook;->sGamesPropsByPackage:Ljava/util/LinkedHashMap;

    invoke-virtual {v0}, Ljava/util/LinkedHashMap;->clear()V

    .line 203
    const-string v0, "gamesPropsByPackage"

    invoke-virtual {p0, v0}, Landroid/os/Bundle;->getBundle(Ljava/lang/String;)Landroid/os/Bundle;

    move-result-object p0

    if-eqz p0, :cond_90

    .line 205
    invoke-virtual {p0}, Landroid/os/Bundle;->keySet()Ljava/util/Set;

    move-result-object v0

    invoke-interface {v0}, Ljava/util/Set;->iterator()Ljava/util/Iterator;

    move-result-object v0

    :cond_69
    :goto_69
    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z

    move-result v1

    if-eqz v1, :cond_90

    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Ljava/lang/String;

    .line 206
    invoke-static {v1}, Lcom/ur/manager/UrInstrumentationHook;->trimToNull(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v2

    .line 207
    invoke-virtual {p0, v1}, Landroid/os/Bundle;->getBundle(Ljava/lang/String;)Landroid/os/Bundle;

    move-result-object v1

    .line 208
    invoke-static {v1}, Lcom/ur/manager/UrInstrumentationHook;->propsFromBundle(Landroid/os/Bundle;)Ljava/util/LinkedHashMap;

    move-result-object v1

    if-eqz v2, :cond_69

    .line 209
    invoke-virtual {v1}, Ljava/util/LinkedHashMap;->isEmpty()Z

    move-result v3

    if-eqz v3, :cond_8a

    goto :goto_69

    .line 212
    :cond_8a
    sget-object v3, Lcom/ur/manager/UrInstrumentationHook;->sGamesPropsByPackage:Ljava/util/LinkedHashMap;

    invoke-virtual {v3, v2, v1}, Ljava/util/LinkedHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    goto :goto_69

    .line 216
    :cond_90
    sput-wide p1, Lcom/ur/manager/UrInstrumentationHook;->sCachedConfigVersion:J

    const/4 p0, 0x1

    .line 217
    sput-boolean p0, Lcom/ur/manager/UrInstrumentationHook;->sHasLoadedConfig:Z

    return-void
.end method
