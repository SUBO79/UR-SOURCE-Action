.class public final Lcom/mod/dualsignal/DualSignal;
.super Ljava/lang/Object;
.source "DualSignal.java"


# annotations
.annotation system Ldalvik/annotation/MemberClasses;
    value = {
        Lcom/mod/dualsignal/DualSignal$Dark;,
        Lcom/mod/dualsignal/DualSignal$BarsDrawable;
    }
.end annotation


# static fields
.field public static final KEY:Ljava/lang/String; = "dual_signal_enable"

.field private static final LOCK:Ljava/lang/Object;

.field private static final PKG:Ljava/lang/String; = "com.android.systemui"

.field private static final TYPE_UP_DP:F = 1.8f

.field private static final sDark:Ljava/util/Map;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/Map<",
            "Landroid/view/ViewGroup;",
            "Lcom/mod/dualsignal/DualSignal$Dark;",
            ">;"
        }
    .end annotation
.end field

.field private static final sDataSim:Ljava/util/Map;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/Map<",
            "Ljava/lang/Integer;",
            "Ljava/lang/Boolean;",
            ">;"
        }
    .end annotation
.end field

.field private static volatile sEnabled:Z

.field private static sIconH:I

.field private static sIdContainer:I

.field private static sIdSlot:I

.field private static final sLevels:Ljava/util/Map;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/Map<",
            "Ljava/lang/Integer;",
            "Ljava/lang/Integer;",
            ">;"
        }
    .end annotation
.end field

.field private static final sMain:Landroid/os/Handler;

.field private static volatile sNetCtrl:Ljava/lang/Object;

.field private static sObserving:Z

.field private static final sRefresh:Ljava/lang/Runnable;

.field private static final sSlots:Ljava/util/Map;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/Map<",
            "Ljava/lang/Integer;",
            "Ljava/lang/Integer;",
            ">;"
        }
    .end annotation
.end field

.field private static final sViews:Ljava/util/Map;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/Map<",
            "Landroid/view/ViewGroup;",
            "Ljava/lang/Boolean;",
            ">;"
        }
    .end annotation
.end field

.field private static final sWantVisible:Ljava/util/Map;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/Map<",
            "Landroid/view/ViewGroup;",
            "Ljava/lang/Boolean;",
            ">;"
        }
    .end annotation
.end field


# direct methods
.method static bridge synthetic -$$Nest$sfgetsDataSim()Ljava/util/Map;
    .registers 1

    sget-object v0, Lcom/mod/dualsignal/DualSignal;->sDataSim:Ljava/util/Map;

    return-object v0
.end method

.method static bridge synthetic -$$Nest$sfgetsSlots()Ljava/util/Map;
    .registers 1

    sget-object v0, Lcom/mod/dualsignal/DualSignal;->sSlots:Ljava/util/Map;

    return-object v0
.end method

.method static bridge synthetic -$$Nest$sfputsEnabled(Z)V
    .registers 1

    sput-boolean p0, Lcom/mod/dualsignal/DualSignal;->sEnabled:Z

    return-void
.end method

.method static bridge synthetic -$$Nest$smreadEnabled(Landroid/content/ContentResolver;)Z
    .registers 1

    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->readEnabled(Landroid/content/ContentResolver;)Z

    move-result p0

    return p0
.end method

.method static bridge synthetic -$$Nest$smrefreshNow()V
    .registers 0

    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->refreshNow()V

    return-void
.end method

.method static constructor <clinit>()V
    .registers 2

    .line 54
    new-instance v0, Ljava/util/concurrent/ConcurrentHashMap;

    invoke-direct {v0}, Ljava/util/concurrent/ConcurrentHashMap;-><init>()V

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    .line 55
    new-instance v0, Ljava/util/concurrent/ConcurrentHashMap;

    invoke-direct {v0}, Ljava/util/concurrent/ConcurrentHashMap;-><init>()V

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->sDataSim:Ljava/util/Map;

    .line 56
    new-instance v0, Ljava/util/concurrent/ConcurrentHashMap;

    invoke-direct {v0}, Ljava/util/concurrent/ConcurrentHashMap;-><init>()V

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->sSlots:Ljava/util/Map;

    .line 60
    new-instance v0, Ljava/lang/Object;

    invoke-direct {v0}, Ljava/lang/Object;-><init>()V

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->LOCK:Ljava/lang/Object;

    .line 61
    new-instance v0, Ljava/util/WeakHashMap;

    invoke-direct {v0}, Ljava/util/WeakHashMap;-><init>()V

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->sViews:Ljava/util/Map;

    .line 62
    new-instance v0, Ljava/util/WeakHashMap;

    invoke-direct {v0}, Ljava/util/WeakHashMap;-><init>()V

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->sDark:Ljava/util/Map;

    .line 63
    new-instance v0, Ljava/util/WeakHashMap;

    invoke-direct {v0}, Ljava/util/WeakHashMap;-><init>()V

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->sWantVisible:Ljava/util/Map;

    .line 69
    new-instance v0, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v1

    invoke-direct {v0, v1}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->sMain:Landroid/os/Handler;

    .line 70
    new-instance v0, Lcom/mod/dualsignal/DualSignal$1;

    invoke-direct {v0}, Lcom/mod/dualsignal/DualSignal$1;-><init>()V

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->sRefresh:Ljava/lang/Runnable;

    .line 84
    const/4 v0, 0x1

    sput-boolean v0, Lcom/mod/dualsignal/DualSignal;->sEnabled:Z

    return-void
.end method

.method private constructor <init>()V
    .registers 1

    .line 79
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method private static activeCount()I
    .registers 3

    .line 442
    sget-object v0, Lcom/mod/dualsignal/DualSignal;->sNetCtrl:Ljava/lang/Object;

    .line 443
    const/4 v1, 0x0

    if-nez v0, :cond_6

    return v1

    .line 444
    :cond_6
    :try_start_6
    const-string v2, "mMobileSignalControllers"

    invoke-static {v0, v2}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/util/SparseArray;

    invoke-virtual {v0}, Landroid/util/SparseArray;->size()I

    move-result v0
    :try_end_12
    .catchall {:try_start_6 .. :try_end_12} :catchall_13

    return v0

    .line 445
    :catchall_13
    move-exception v0

    return v1
.end method

.method public static adjustTypeTop(ILandroid/view/View;)I
    .registers 4

    .line 253
    if-eqz p1, :cond_38

    :try_start_2
    sget v0, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    if-nez v0, :cond_7

    goto :goto_38

    .line 254
    :cond_7
    invoke-virtual {p1}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v0

    .line 255
    instance-of v1, v0, Landroid/view/ViewGroup;

    if-nez v1, :cond_10

    return p0

    .line 256
    :cond_10
    check-cast v0, Landroid/view/ViewGroup;

    sget v1, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    invoke-virtual {v0, v1}, Landroid/view/ViewGroup;->findViewById(I)Landroid/view/View;

    move-result-object v0

    .line 257
    if-eqz v0, :cond_35

    invoke-virtual {v0}, Landroid/view/View;->getVisibility()I

    move-result v0

    if-eqz v0, :cond_21

    goto :goto_35

    .line 258
    :cond_21
    invoke-virtual {p1}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object p1

    invoke-virtual {p1}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object p1

    iget p1, p1, Landroid/util/DisplayMetrics;->density:F

    .line 259
    const v0, 0x3fe66666    # 1.8f

    mul-float/2addr p1, v0

    invoke-static {p1}, Ljava/lang/Math;->round(F)I

    move-result p1
    :try_end_33
    .catchall {:try_start_2 .. :try_end_33} :catchall_36

    sub-int/2addr p0, p1

    return p0

    .line 257
    :cond_35
    :goto_35
    return p0

    .line 260
    :catchall_36
    move-exception p1

    .line 261
    return p0

    .line 253
    :cond_38
    :goto_38
    return p0
.end method

.method private static call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;
    .registers 6
    .annotation system Ldalvik/annotation/Throws;
        value = {
            Ljava/lang/Exception;
        }
    .end annotation

    .line 552
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v0

    :goto_4
    if-eqz v0, :cond_1e

    .line 553
    const/4 v1, 0x0

    :try_start_7
    new-array v2, v1, [Ljava/lang/Class;

    invoke-virtual {v0, p1, v2}, Ljava/lang/Class;->getDeclaredMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v2

    const/4 v3, 0x1

    invoke-virtual {v2, v3}, Ljava/lang/reflect/Method;->setAccessible(Z)V

    new-array v1, v1, [Ljava/lang/Object;

    invoke-virtual {v2, p0, v1}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0
    :try_end_17
    .catch Ljava/lang/NoSuchMethodException; {:try_start_7 .. :try_end_17} :catch_18

    return-object p0

    .line 554
    :catch_18
    move-exception v1

    .line 552
    invoke-virtual {v0}, Ljava/lang/Class;->getSuperclass()Ljava/lang/Class;

    move-result-object v0

    goto :goto_4

    .line 556
    :cond_1e
    new-instance p0, Ljava/lang/NoSuchMethodException;

    invoke-direct {p0, p1}, Ljava/lang/NoSuchMethodException;-><init>(Ljava/lang/String;)V

    throw p0
.end method

.method private static ensureContainer(Landroid/view/ViewGroup;)Landroid/view/View;
    .registers 11

    .line 355
    const-string v0, "topMargin"

    const-string v1, "bottomToBottom"

    const-string v2, "topToTop"

    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->ensureIds()V

    .line 356
    sget v3, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    invoke-virtual {p0, v3}, Landroid/view/ViewGroup;->findViewById(I)Landroid/view/View;

    move-result-object v3

    .line 357
    if-eqz v3, :cond_12

    return-object v3

    .line 359
    :cond_12
    const-string v3, "mobile_signal_container"

    invoke-static {p0, v3}, Lcom/mod/dualsignal/DualSignal;->findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;

    move-result-object v3

    check-cast v3, Landroid/view/ViewGroup;

    .line 360
    if-nez v3, :cond_1e

    const/4 p0, 0x0

    return-object p0

    .line 362
    :cond_1e
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object p0

    .line 363
    new-instance v4, Landroid/widget/FrameLayout;

    invoke-direct {v4, p0}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;)V

    .line 364
    sget v5, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    invoke-virtual {v4, v5}, Landroid/widget/FrameLayout;->setId(I)V

    .line 365
    new-instance v5, Landroid/widget/ImageView;

    invoke-direct {v5, p0}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;)V

    .line 366
    sget p0, Lcom/mod/dualsignal/DualSignal;->sIdSlot:I

    invoke-virtual {v5, p0}, Landroid/widget/ImageView;->setId(I)V

    .line 368
    new-instance p0, Landroid/view/ViewGroup$LayoutParams;

    const/4 v6, -0x2

    invoke-direct {p0, v6, v6}, Landroid/view/ViewGroup$LayoutParams;-><init>(II)V

    invoke-virtual {v4, v5, p0}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 369
    new-instance p0, Landroid/view/ViewGroup$LayoutParams;

    invoke-direct {p0, v6, v6}, Landroid/view/ViewGroup$LayoutParams;-><init>(II)V

    invoke-virtual {v3, v4, p0}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 373
    :try_start_47
    invoke-virtual {v4}, Landroid/widget/FrameLayout;->getLayoutParams()Landroid/view/ViewGroup$LayoutParams;

    move-result-object p0

    .line 374
    const-string v5, "endToEnd"

    const/4 v6, 0x0

    invoke-static {p0, v5, v6}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 375
    invoke-static {p0, v2, v6}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 376
    invoke-static {p0, v1, v6}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 377
    move-object v5, p0

    check-cast v5, Landroid/view/ViewGroup$LayoutParams;

    invoke-virtual {v4, p0}, Landroid/widget/FrameLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V
    :try_end_5d
    .catchall {:try_start_47 .. :try_end_5d} :catchall_5e

    goto :goto_5f

    .line 378
    :catchall_5e
    move-exception p0

    :goto_5f
    nop

    .line 380
    const-string p0, "mobile_type"

    invoke-static {v3, p0}, Lcom/mod/dualsignal/DualSignal;->findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;

    move-result-object p0

    .line 381
    const-string v5, "endToStart"

    if-eqz p0, :cond_a3

    .line 383
    :try_start_6a
    invoke-virtual {p0}, Landroid/view/View;->getLayoutParams()Landroid/view/ViewGroup$LayoutParams;

    move-result-object v6

    .line 384
    sget v7, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    invoke-static {v6, v5, v7}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 385
    sget v7, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    invoke-static {v6, v2, v7}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 386
    invoke-virtual {v6}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v7

    invoke-static {v7, v0}, Lcom/mod/dualsignal/DualSignal;->field(Ljava/lang/Class;Ljava/lang/String;)Ljava/lang/reflect/Field;

    move-result-object v7

    invoke-virtual {v7, v6}, Ljava/lang/reflect/Field;->getInt(Ljava/lang/Object;)I

    move-result v7

    .line 387
    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v8

    invoke-virtual {v8}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v8

    iget v8, v8, Landroid/util/DisplayMetrics;->density:F

    const v9, 0x3fe66666    # 1.8f

    mul-float/2addr v8, v9

    invoke-static {v8}, Ljava/lang/Math;->round(F)I

    move-result v8

    sub-int/2addr v7, v8

    invoke-static {v6, v0, v7}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 388
    move-object v0, v6

    check-cast v0, Landroid/view/ViewGroup$LayoutParams;

    invoke-virtual {p0, v6}, Landroid/view/View;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V
    :try_end_a0
    .catchall {:try_start_6a .. :try_end_a0} :catchall_a1

    goto :goto_a2

    .line 389
    :catchall_a1
    move-exception p0

    :goto_a2
    nop

    .line 391
    :cond_a3
    const-string p0, "mobile_left_mobile_inout"

    invoke-static {v3, p0}, Lcom/mod/dualsignal/DualSignal;->findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;

    move-result-object p0

    .line 392
    if-eqz p0, :cond_c6

    .line 394
    :try_start_ab
    invoke-virtual {p0}, Landroid/view/View;->getLayoutParams()Landroid/view/ViewGroup$LayoutParams;

    move-result-object v0

    .line 395
    sget v3, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    invoke-static {v0, v5, v3}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 396
    sget v3, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    invoke-static {v0, v1, v3}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 397
    const/4 v1, -0x1

    invoke-static {v0, v2, v1}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 398
    move-object v1, v0

    check-cast v1, Landroid/view/ViewGroup$LayoutParams;

    invoke-virtual {p0, v0}, Landroid/view/View;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V
    :try_end_c3
    .catchall {:try_start_ab .. :try_end_c3} :catchall_c4

    goto :goto_c5

    .line 399
    :catchall_c4
    move-exception p0

    :goto_c5
    nop

    .line 401
    :cond_c6
    return-object v4
.end method

.method private static ensureIds()V
    .registers 1

    .line 526
    sget v0, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    if-eqz v0, :cond_5

    return-void

    .line 527
    :cond_5
    invoke-static {}, Landroid/view/View;->generateViewId()I

    move-result v0

    sput v0, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    .line 528
    invoke-static {}, Landroid/view/View;->generateViewId()I

    move-result v0

    sput v0, Lcom/mod/dualsignal/DualSignal;->sIdSlot:I

    .line 529
    return-void
.end method

.method private static ensureObserver(Landroid/content/Context;)V
    .registers 5

    .line 88
    sget-boolean v0, Lcom/mod/dualsignal/DualSignal;->sObserving:Z

    if-nez v0, :cond_2a

    if-nez p0, :cond_7

    goto :goto_2a

    .line 89
    :cond_7
    const/4 v0, 0x1

    sput-boolean v0, Lcom/mod/dualsignal/DualSignal;->sObserving:Z

    .line 91
    const/4 v0, 0x0

    :try_start_b
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object p0

    .line 92
    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->readEnabled(Landroid/content/ContentResolver;)Z

    move-result v1

    sput-boolean v1, Lcom/mod/dualsignal/DualSignal;->sEnabled:Z

    .line 93
    const-string v1, "dual_signal_enable"

    invoke-static {v1}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v1

    new-instance v2, Lcom/mod/dualsignal/DualSignal$2;

    sget-object v3, Lcom/mod/dualsignal/DualSignal;->sMain:Landroid/os/Handler;

    invoke-direct {v2, v3, p0}, Lcom/mod/dualsignal/DualSignal$2;-><init>(Landroid/os/Handler;Landroid/content/ContentResolver;)V

    invoke-virtual {p0, v1, v0, v2}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V
    :try_end_25
    .catchall {:try_start_b .. :try_end_25} :catchall_26

    .line 101
    goto :goto_29

    .line 99
    :catchall_26
    move-exception p0

    .line 100
    sput-boolean v0, Lcom/mod/dualsignal/DualSignal;->sObserving:Z

    .line 102
    :goto_29
    return-void

    .line 88
    :cond_2a
    :goto_2a
    return-void
.end method

.method private static eq(Ljava/lang/Object;Ljava/lang/Object;)Z
    .registers 2

    .line 537
    if-nez p0, :cond_8

    if-nez p1, :cond_6

    const/4 p0, 0x1

    goto :goto_c

    :cond_6
    const/4 p0, 0x0

    goto :goto_c

    :cond_8
    invoke-virtual {p0, p1}, Ljava/lang/Object;->equals(Ljava/lang/Object;)Z

    move-result p0

    :goto_c
    return p0
.end method

.method private static field(Ljava/lang/Class;Ljava/lang/String;)Ljava/lang/reflect/Field;
    .registers 4
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/lang/Class<",
            "*>;",
            "Ljava/lang/String;",
            ")",
            "Ljava/lang/reflect/Field;"
        }
    .end annotation

    .annotation system Ldalvik/annotation/Throws;
        value = {
            Ljava/lang/NoSuchFieldException;
        }
    .end annotation

    .line 540
    nop

    :goto_1
    if-eqz p0, :cond_12

    .line 541
    :try_start_3
    invoke-virtual {p0, p1}, Ljava/lang/Class;->getDeclaredField(Ljava/lang/String;)Ljava/lang/reflect/Field;

    move-result-object v0

    const/4 v1, 0x1

    invoke-virtual {v0, v1}, Ljava/lang/reflect/Field;->setAccessible(Z)V
    :try_end_b
    .catch Ljava/lang/NoSuchFieldException; {:try_start_3 .. :try_end_b} :catch_c

    return-object v0

    .line 542
    :catch_c
    move-exception v0

    .line 540
    invoke-virtual {p0}, Ljava/lang/Class;->getSuperclass()Ljava/lang/Class;

    move-result-object p0

    goto :goto_1

    .line 544
    :cond_12
    new-instance p0, Ljava/lang/NoSuchFieldException;

    invoke-direct {p0, p1}, Ljava/lang/NoSuchFieldException;-><init>(Ljava/lang/String;)V

    throw p0
.end method

.method public static filterIconVisible(Landroid/view/View;Z)Z
    .registers 4

    .line 239
    if-eqz p1, :cond_21

    :try_start_2
    instance-of v0, p0, Landroid/view/ViewGroup;

    if-nez v0, :cond_7

    goto :goto_21

    .line 240
    :cond_7
    check-cast p0, Landroid/view/ViewGroup;

    .line 242
    sget-object v0, Lcom/mod/dualsignal/DualSignal;->LOCK:Ljava/lang/Object;

    monitor-enter v0
    :try_end_c
    .catchall {:try_start_2 .. :try_end_c} :catchall_1f

    :try_start_c
    sget-object v1, Lcom/mod/dualsignal/DualSignal;->sViews:Ljava/util/Map;

    invoke-interface {v1, p0}, Ljava/util/Map;->containsKey(Ljava/lang/Object;)Z

    move-result v1

    monitor-exit v0
    :try_end_13
    .catchall {:try_start_c .. :try_end_13} :catchall_1c

    .line 243
    if-nez v1, :cond_17

    const/4 p0, 0x1

    return p0

    .line 244
    :cond_17
    :try_start_17
    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->isPrimary(Landroid/view/ViewGroup;)Z

    move-result p0
    :try_end_1b
    .catchall {:try_start_17 .. :try_end_1b} :catchall_1f

    return p0

    .line 242
    :catchall_1c
    move-exception p0

    :try_start_1d
    monitor-exit v0
    :try_end_1e
    .catchall {:try_start_1d .. :try_end_1e} :catchall_1c

    :try_start_1e
    throw p0
    :try_end_1f
    .catchall {:try_start_1e .. :try_end_1f} :catchall_1f

    .line 245
    :catchall_1f
    move-exception p0

    .line 246
    return p1

    .line 239
    :cond_21
    :goto_21
    return p1
.end method

.method public static filterVisible(Landroid/view/ViewGroup;Z)Z
    .registers 5

    .line 228
    :try_start_0
    sget-object v0, Lcom/mod/dualsignal/DualSignal;->LOCK:Ljava/lang/Object;

    monitor-enter v0
    :try_end_3
    .catchall {:try_start_0 .. :try_end_3} :catchall_19

    :try_start_3
    sget-object v1, Lcom/mod/dualsignal/DualSignal;->sWantVisible:Ljava/util/Map;

    invoke-static {p1}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v2

    invoke-interface {v1, p0, v2}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    monitor-exit v0
    :try_end_d
    .catchall {:try_start_3 .. :try_end_d} :catchall_16

    .line 229
    if-nez p1, :cond_11

    const/4 p0, 0x0

    return p0

    .line 230
    :cond_11
    :try_start_11
    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->isPrimary(Landroid/view/ViewGroup;)Z

    move-result p0
    :try_end_15
    .catchall {:try_start_11 .. :try_end_15} :catchall_19

    return p0

    .line 228
    :catchall_16
    move-exception p0

    :try_start_17
    monitor-exit v0
    :try_end_18
    .catchall {:try_start_17 .. :try_end_18} :catchall_16

    :try_start_18
    throw p0
    :try_end_19
    .catchall {:try_start_18 .. :try_end_19} :catchall_19

    .line 231
    :catchall_19
    move-exception p0

    .line 232
    return p1
.end method

.method private static findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;
    .registers 5
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "<T:",
            "Landroid/view/View;",
            ">(",
            "Landroid/view/View;",
            "Ljava/lang/String;",
            ")TT;"
        }
    .end annotation

    .line 533
    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    const-string v1, "id"

    const-string v2, "com.android.systemui"

    invoke-virtual {v0, p1, v1, v2}, Landroid/content/res/Resources;->getIdentifier(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I

    move-result p1

    .line 534
    if-nez p1, :cond_10

    const/4 p0, 0x0

    goto :goto_14

    :cond_10
    invoke-virtual {p0, p1}, Landroid/view/View;->findViewById(I)Landroid/view/View;

    move-result-object p0

    :goto_14
    return-object p0
.end method

.method private static get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;
    .registers 3
    .annotation system Ldalvik/annotation/Throws;
        value = {
            Ljava/lang/Exception;
        }
    .end annotation

    .line 547
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v0

    invoke-static {v0, p1}, Lcom/mod/dualsignal/DualSignal;->field(Ljava/lang/Class;Ljava/lang/String;)Ljava/lang/reflect/Field;

    move-result-object p1

    invoke-virtual {p1, p0}, Ljava/lang/reflect/Field;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method private static iconHeight(Landroid/content/res/Resources;)I
    .registers 4

    .line 517
    sget v0, Lcom/mod/dualsignal/DualSignal;->sIconH:I

    if-lez v0, :cond_7

    sget p0, Lcom/mod/dualsignal/DualSignal;->sIconH:I

    return p0

    .line 518
    :cond_7
    const-string v0, "dimen"

    const-string v1, "com.android.systemui"

    const-string v2, "status_bar_icon_height"

    invoke-virtual {p0, v2, v0, v1}, Landroid/content/res/Resources;->getIdentifier(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I

    move-result v0

    .line 519
    if-eqz v0, :cond_18

    invoke-virtual {p0, v0}, Landroid/content/res/Resources;->getDimensionPixelSize(I)I

    move-result p0

    goto :goto_25

    :cond_18
    invoke-virtual {p0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object p0

    iget p0, p0, Landroid/util/DisplayMetrics;->density:F

    const/high16 v0, 0x41a00000    # 20.0f

    mul-float/2addr p0, v0

    invoke-static {p0}, Ljava/lang/Math;->round(F)I

    move-result p0

    :goto_25
    sput p0, Lcom/mod/dualsignal/DualSignal;->sIconH:I

    .line 520
    sget p0, Lcom/mod/dualsignal/DualSignal;->sIconH:I

    return p0
.end method

.method private static isDual()Z
    .registers 2

    .line 108
    sget-boolean v0, Lcom/mod/dualsignal/DualSignal;->sEnabled:Z

    if-eqz v0, :cond_c

    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->activeCount()I

    move-result v0

    const/4 v1, 0x1

    if-le v0, v1, :cond_c

    goto :goto_d

    :cond_c
    const/4 v1, 0x0

    :goto_d
    return v1
.end method

.method private static isPrimary(Landroid/view/ViewGroup;)Z
    .registers 5

    .line 433
    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->isDual()Z

    move-result v0

    const/4 v1, 0x1

    if-eqz v0, :cond_47

    sget-object v0, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {v0}, Ljava/util/Map;->size()I

    move-result v0

    const/4 v2, 0x2

    if-ge v0, v2, :cond_11

    goto :goto_47

    .line 435
    :cond_11
    :try_start_11
    const-string v0, "subId"

    invoke-static {p0, v0}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Integer;

    invoke-virtual {p0}, Ljava/lang/Integer;->intValue()I

    move-result p0
    :try_end_1d
    .catchall {:try_start_11 .. :try_end_1d} :catchall_45

    .line 436
    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->orderedIds()Ljava/util/List;

    move-result-object v0

    .line 437
    invoke-interface {v0}, Ljava/util/List;->isEmpty()Z

    move-result v2

    if-nez v2, :cond_44

    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-static {p0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v3

    invoke-interface {v2, v3}, Ljava/util/Map;->containsKey(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_34

    goto :goto_44

    .line 438
    :cond_34
    const/4 v2, 0x0

    invoke-interface {v0, v2}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/lang/Integer;

    invoke-virtual {v0}, Ljava/lang/Integer;->intValue()I

    move-result v0

    if-ne v0, p0, :cond_42

    goto :goto_43

    :cond_42
    move v1, v2

    :goto_43
    return v1

    .line 437
    :cond_44
    :goto_44
    return v1

    .line 435
    :catchall_45
    move-exception p0

    return v1

    .line 433
    :cond_47
    :goto_47
    return v1
.end method

.method public static onDarkView(Landroid/view/View;IZZ)V
    .registers 8

    .line 214
    :try_start_0
    instance-of v0, p0, Landroid/view/ViewGroup;

    if-nez v0, :cond_5

    return-void

    .line 215
    :cond_5
    check-cast p0, Landroid/view/ViewGroup;

    .line 217
    sget-object v0, Lcom/mod/dualsignal/DualSignal;->LOCK:Ljava/lang/Object;

    monitor-enter v0
    :try_end_a
    .catchall {:try_start_0 .. :try_end_a} :catchall_26

    .line 218
    :try_start_a
    sget-object v1, Lcom/mod/dualsignal/DualSignal;->sViews:Ljava/util/Map;

    invoke-interface {v1, p0}, Ljava/util/Map;->containsKey(Ljava/lang/Object;)Z

    move-result v1

    .line 219
    if-eqz v1, :cond_1c

    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sDark:Ljava/util/Map;

    new-instance v3, Lcom/mod/dualsignal/DualSignal$Dark;

    invoke-direct {v3, p2, p3, p1}, Lcom/mod/dualsignal/DualSignal$Dark;-><init>(ZZI)V

    invoke-interface {v2, p0, v3}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    .line 220
    :cond_1c
    monitor-exit v0
    :try_end_1d
    .catchall {:try_start_a .. :try_end_1d} :catchall_23

    .line 221
    if-eqz v1, :cond_27

    :try_start_1f
    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->refreshView(Landroid/view/ViewGroup;)V
    :try_end_22
    .catchall {:try_start_1f .. :try_end_22} :catchall_26

    goto :goto_27

    .line 220
    :catchall_23
    move-exception p0

    :try_start_24
    monitor-exit v0
    :try_end_25
    .catchall {:try_start_24 .. :try_end_25} :catchall_23

    :try_start_25
    throw p0
    :try_end_26
    .catchall {:try_start_25 .. :try_end_26} :catchall_26

    .line 222
    :catchall_26
    move-exception p0

    :cond_27
    :goto_27
    nop

    .line 223
    return-void
.end method

.method public static onNotify(Ljava/lang/Object;)V
    .registers 9

    .line 115
    :try_start_0
    sget-object v0, Lcom/mod/dualsignal/DualSignal;->sNetCtrl:Ljava/lang/Object;
    :try_end_2
    .catchall {:try_start_0 .. :try_end_2} :catchall_102

    if-nez v0, :cond_e

    .line 116
    :try_start_4
    const-string v0, "mNetworkController"

    invoke-static {p0, v0}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    sput-object v0, Lcom/mod/dualsignal/DualSignal;->sNetCtrl:Ljava/lang/Object;
    :try_end_c
    .catchall {:try_start_4 .. :try_end_c} :catchall_d

    goto :goto_e

    :catchall_d
    move-exception v0

    .line 118
    :cond_e
    :goto_e
    :try_start_e
    const-string v0, "mSubscriptionInfo"

    invoke-static {p0, v0}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    .line 119
    if-nez v0, :cond_17

    return-void

    .line 120
    :cond_17
    const-string v1, "getSubscriptionId"

    invoke-static {v0, v1}, Lcom/mod/dualsignal/DualSignal;->call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Ljava/lang/Integer;

    invoke-virtual {v1}, Ljava/lang/Integer;->intValue()I

    move-result v1
    :try_end_23
    .catchall {:try_start_e .. :try_end_23} :catchall_102

    .line 122
    :try_start_23
    const-string v2, "getSimSlotIndex"

    invoke-static {v0, v2}, Lcom/mod/dualsignal/DualSignal;->call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/lang/Integer;

    invoke-virtual {v0}, Ljava/lang/Integer;->intValue()I

    move-result v0
    :try_end_2f
    .catchall {:try_start_23 .. :try_end_2f} :catchall_30

    goto :goto_35

    .line 123
    :catchall_30
    move-exception v0

    :try_start_31
    invoke-static {v1}, Landroid/telephony/SubscriptionManager;->getSlotIndex(I)I

    move-result v0

    :goto_35
    nop

    .line 125
    const-string v2, "mCurrentState"

    invoke-static {p0, v2}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object p0

    .line 126
    const-string v2, "dataSim"

    invoke-static {p0, v2}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/Boolean;

    invoke-virtual {v2}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v2

    .line 127
    const-string v3, "connected"

    invoke-static {p0, v3}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v3

    check-cast v3, Ljava/lang/Boolean;

    invoke-virtual {v3}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v3
    :try_end_54
    .catchall {:try_start_31 .. :try_end_54} :catchall_102

    .line 128
    nop

    .line 129
    :try_start_55
    const-string v4, "enabled"

    invoke-static {p0, v4}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v4

    check-cast v4, Ljava/lang/Boolean;

    invoke-virtual {v4}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v4
    :try_end_61
    .catchall {:try_start_55 .. :try_end_61} :catchall_62

    goto :goto_64

    :catchall_62
    move-exception v4

    const/4 v4, 0x1

    .line 131
    :goto_64
    nop

    .line 132
    const/4 v5, 0x0

    if-eqz v3, :cond_8e

    .line 134
    :try_start_68
    const-string v6, "signalStrength"

    invoke-static {p0, v6}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v6

    .line 135
    if-eqz v6, :cond_7d

    const-string v7, "getMiuiLevel"

    invoke-static {v6, v7}, Lcom/mod/dualsignal/DualSignal;->call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v6

    check-cast v6, Ljava/lang/Integer;

    invoke-virtual {v6}, Ljava/lang/Integer;->intValue()I

    move-result p0
    :try_end_7c
    .catchall {:try_start_68 .. :try_end_7c} :catchall_7f

    goto :goto_7e

    :cond_7d
    move p0, v5

    .line 138
    :goto_7e
    goto :goto_8f

    .line 136
    :catchall_7f
    move-exception v6

    .line 137
    :try_start_80
    const-string v6, "level"

    invoke-static {p0, v6}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Integer;

    invoke-virtual {p0}, Ljava/lang/Integer;->intValue()I

    move-result p0
    :try_end_8c
    .catchall {:try_start_80 .. :try_end_8c} :catchall_8d

    goto :goto_8f

    :catchall_8d
    move-exception p0

    .line 140
    :cond_8e
    move p0, v5

    :goto_8f
    const/4 v6, 0x2

    if-lt p0, v6, :cond_94

    add-int/lit8 p0, p0, 0x1

    .line 141
    :cond_94
    :try_start_94
    sget-object v6, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v7

    invoke-interface {v6, v7}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v6

    check-cast v6, Ljava/lang/Integer;

    .line 142
    if-eqz v6, :cond_a6

    invoke-virtual {v6}, Ljava/lang/Integer;->intValue()I

    move-result v5

    .line 143
    :cond_a6
    if-nez v3, :cond_af

    if-eqz v4, :cond_af

    if-nez p0, :cond_af

    if-lez v5, :cond_af

    move p0, v5

    .line 145
    :cond_af
    sget-object v3, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v4

    invoke-static {p0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v5

    invoke-interface {v3, v4, v5}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v3

    check-cast v3, Ljava/lang/Integer;

    .line 146
    sget-object v4, Lcom/mod/dualsignal/DualSignal;->sDataSim:Ljava/util/Map;

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v5

    invoke-static {v2}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v6

    invoke-interface {v4, v5, v6}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v4

    check-cast v4, Ljava/lang/Boolean;

    .line 147
    sget-object v5, Lcom/mod/dualsignal/DualSignal;->sSlots:Ljava/util/Map;

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v6

    invoke-interface {v5, v1, v6}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Ljava/lang/Integer;

    .line 149
    invoke-static {p0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p0

    invoke-static {v3, p0}, Lcom/mod/dualsignal/DualSignal;->eq(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_fe

    invoke-static {v2}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object p0

    invoke-static {v4, p0}, Lcom/mod/dualsignal/DualSignal;->eq(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_fe

    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object p0

    invoke-static {v1, p0}, Lcom/mod/dualsignal/DualSignal;->eq(Ljava/lang/Object;Ljava/lang/Object;)Z

    move-result p0

    if-eqz p0, :cond_fe

    return-void

    .line 150
    :cond_fe
    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->refreshAll()V
    :try_end_101
    .catchall {:try_start_94 .. :try_end_101} :catchall_102

    goto :goto_103

    .line 151
    :catchall_102
    move-exception p0

    :goto_103
    nop

    .line 152
    return-void
.end method

.method public static onSubsChanged(Ljava/lang/Object;Ljava/util/List;)V
    .registers 10
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/lang/Object;",
            "Ljava/util/List<",
            "*>;)V"
        }
    .end annotation

    .line 156
    :try_start_0
    sput-object p0, Lcom/mod/dualsignal/DualSignal;->sNetCtrl:Ljava/lang/Object;

    .line 157
    if-nez p1, :cond_5

    return-void

    .line 158
    :cond_5
    const-string v0, "mCurrentSubscriptions"

    invoke-static {p0, v0}, Lcom/mod/dualsignal/DualSignal;->get(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/util/List;

    .line 160
    new-instance v0, Ljava/util/HashSet;

    invoke-direct {v0}, Ljava/util/HashSet;-><init>()V

    .line 161
    new-instance v1, Ljava/util/HashMap;

    invoke-direct {v1}, Ljava/util/HashMap;-><init>()V

    .line 162
    invoke-interface {p1}, Ljava/util/List;->iterator()Ljava/util/Iterator;

    move-result-object v2

    :goto_1b
    invoke-interface {v2}, Ljava/util/Iterator;->hasNext()Z

    move-result v3

    const/4 v4, 0x0

    if-eqz v3, :cond_5f

    invoke-interface {v2}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v3
    :try_end_26
    .catchall {:try_start_0 .. :try_end_26} :catchall_137

    .line 163
    if-nez v3, :cond_29

    goto :goto_1b

    .line 164
    :cond_29
    nop

    .line 165
    :try_start_2a
    const-string v5, "getSubscriptionId"

    invoke-static {v3, v5}, Lcom/mod/dualsignal/DualSignal;->call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v5

    check-cast v5, Ljava/lang/Integer;
    :try_end_32
    .catchall {:try_start_2a .. :try_end_32} :catchall_34

    move-object v4, v5

    goto :goto_35

    :catchall_34
    move-exception v5

    .line 166
    :goto_35
    if-nez v4, :cond_38

    goto :goto_1b

    .line 167
    :cond_38
    :try_start_38
    invoke-interface {v0, v4}, Ljava/util/Set;->add(Ljava/lang/Object;)Z
    :try_end_3b
    .catchall {:try_start_38 .. :try_end_3b} :catchall_137

    .line 168
    :try_start_3b
    const-string v5, "getSimSlotIndex"

    invoke-static {v3, v5}, Lcom/mod/dualsignal/DualSignal;->call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v3

    check-cast v3, Ljava/lang/Integer;
    :try_end_43
    .catchall {:try_start_3b .. :try_end_43} :catchall_44

    .line 169
    :goto_43
    goto :goto_52

    :catchall_44
    move-exception v3

    :try_start_45
    invoke-virtual {v4}, Ljava/lang/Integer;->intValue()I

    move-result v3

    invoke-static {v3}, Landroid/telephony/SubscriptionManager;->getSlotIndex(I)I

    move-result v3

    invoke-static {v3}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v3

    goto :goto_43

    .line 170
    :goto_52
    if-eqz v3, :cond_5e

    invoke-virtual {v3}, Ljava/lang/Integer;->intValue()I

    move-result v5

    const/4 v6, -0x1

    if-eq v5, v6, :cond_5e

    invoke-interface {v1, v4, v3}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    .line 171
    :cond_5e
    goto :goto_1b

    .line 173
    :cond_5f
    if-eqz p0, :cond_127

    invoke-interface {p0}, Ljava/util/List;->size()I

    move-result p0

    invoke-interface {p1}, Ljava/util/List;->size()I

    move-result p1

    if-eq p0, p1, :cond_6d

    goto/16 :goto_127

    .line 175
    :cond_6d
    invoke-interface {v0}, Ljava/util/Set;->isEmpty()Z

    move-result p0

    if-nez p0, :cond_138

    .line 176
    new-instance p0, Ljava/util/ArrayList;

    sget-object p1, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {p1}, Ljava/util/Map;->keySet()Ljava/util/Set;

    move-result-object p1

    invoke-direct {p0, p1}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V

    invoke-virtual {p0}, Ljava/util/ArrayList;->iterator()Ljava/util/Iterator;

    move-result-object p0

    :goto_82
    invoke-interface {p0}, Ljava/util/Iterator;->hasNext()Z

    move-result p1

    if-eqz p1, :cond_138

    invoke-interface {p0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object p1

    check-cast p1, Ljava/lang/Integer;

    .line 177
    invoke-interface {v0, p1}, Ljava/util/Set;->contains(Ljava/lang/Object;)Z

    move-result v2

    if-eqz v2, :cond_95

    goto :goto_82

    .line 178
    :cond_95
    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {v2, p1}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/Integer;

    .line 179
    sget-object v3, Lcom/mod/dualsignal/DualSignal;->sSlots:Ljava/util/Map;

    invoke-interface {v3, p1}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v3

    check-cast v3, Ljava/lang/Integer;

    .line 180
    nop

    .line 181
    if-eqz v3, :cond_dc

    .line 182
    invoke-interface {v1}, Ljava/util/Map;->entrySet()Ljava/util/Set;

    move-result-object v5

    invoke-interface {v5}, Ljava/util/Set;->iterator()Ljava/util/Iterator;

    move-result-object v5

    :goto_b0
    invoke-interface {v5}, Ljava/util/Iterator;->hasNext()Z

    move-result v6

    if-eqz v6, :cond_dc

    invoke-interface {v5}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v6

    check-cast v6, Ljava/util/Map$Entry;

    .line 183
    invoke-interface {v6}, Ljava/util/Map$Entry;->getValue()Ljava/lang/Object;

    move-result-object v7

    check-cast v7, Ljava/lang/Integer;

    invoke-virtual {v7, v3}, Ljava/lang/Integer;->equals(Ljava/lang/Object;)Z

    move-result v7

    if-eqz v7, :cond_db

    invoke-interface {v6}, Ljava/util/Map$Entry;->getKey()Ljava/lang/Object;

    move-result-object v7

    check-cast v7, Ljava/lang/Integer;

    invoke-virtual {v7, p1}, Ljava/lang/Integer;->equals(Ljava/lang/Object;)Z

    move-result v7

    if-nez v7, :cond_db

    invoke-interface {v6}, Ljava/util/Map$Entry;->getKey()Ljava/lang/Object;

    move-result-object v5

    check-cast v5, Ljava/lang/Integer;

    goto :goto_dd

    .line 184
    :cond_db
    goto :goto_b0

    .line 186
    :cond_dc
    move-object v5, v4

    :goto_dd
    if-eqz v5, :cond_116

    if-eqz v2, :cond_116

    invoke-virtual {v2}, Ljava/lang/Integer;->intValue()I

    move-result v6

    if-lez v6, :cond_116

    .line 187
    sget-object v6, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {v6, v5}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v6

    check-cast v6, Ljava/lang/Integer;

    .line 188
    if-eqz v6, :cond_f7

    invoke-virtual {v6}, Ljava/lang/Integer;->intValue()I

    move-result v6

    if-gtz v6, :cond_116

    .line 189
    :cond_f7
    sget-object v6, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {v6, v5, v2}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    .line 190
    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sDataSim:Ljava/util/Map;

    sget-object v6, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    sget-object v7, Lcom/mod/dualsignal/DualSignal;->sDataSim:Ljava/util/Map;

    invoke-interface {v7, p1}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v7

    invoke-virtual {v6, v7}, Ljava/lang/Boolean;->equals(Ljava/lang/Object;)Z

    move-result v6

    invoke-static {v6}, Ljava/lang/Boolean;->valueOf(Z)Ljava/lang/Boolean;

    move-result-object v6

    invoke-interface {v2, v5, v6}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    .line 191
    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sSlots:Ljava/util/Map;

    invoke-interface {v2, v5, v3}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    .line 194
    :cond_116
    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {v2, p1}, Ljava/util/Map;->remove(Ljava/lang/Object;)Ljava/lang/Object;

    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sDataSim:Ljava/util/Map;

    invoke-interface {v2, p1}, Ljava/util/Map;->remove(Ljava/lang/Object;)Ljava/lang/Object;

    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sSlots:Ljava/util/Map;

    invoke-interface {v2, p1}, Ljava/util/Map;->remove(Ljava/lang/Object;)Ljava/lang/Object;

    .line 195
    goto/16 :goto_82

    .line 174
    :cond_127
    :goto_127
    sget-object p0, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {p0}, Ljava/util/Map;->clear()V

    sget-object p0, Lcom/mod/dualsignal/DualSignal;->sDataSim:Ljava/util/Map;

    invoke-interface {p0}, Ljava/util/Map;->clear()V

    sget-object p0, Lcom/mod/dualsignal/DualSignal;->sSlots:Ljava/util/Map;

    invoke-interface {p0}, Ljava/util/Map;->clear()V
    :try_end_136
    .catchall {:try_start_45 .. :try_end_136} :catchall_137

    goto :goto_138

    .line 197
    :catchall_137
    move-exception p0

    :cond_138
    :goto_138
    nop

    .line 198
    return-void
.end method

.method public static onViewBound(Landroid/view/ViewGroup;I)V
    .registers 4

    .line 204
    if-eqz p0, :cond_2a

    :try_start_2
    const-string p1, "mobile_signal_container"

    invoke-static {p0, p1}, Lcom/mod/dualsignal/DualSignal;->findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;

    move-result-object p1

    if-nez p1, :cond_b

    goto :goto_2a

    .line 205
    :cond_b
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object p1

    invoke-static {p1}, Lcom/mod/dualsignal/DualSignal;->ensureObserver(Landroid/content/Context;)V

    .line 206
    sget-object p1, Lcom/mod/dualsignal/DualSignal;->LOCK:Ljava/lang/Object;

    monitor-enter p1
    :try_end_15
    .catchall {:try_start_2 .. :try_end_15} :catchall_27

    :try_start_15
    sget-object v0, Lcom/mod/dualsignal/DualSignal;->sViews:Ljava/util/Map;

    sget-object v1, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    invoke-interface {v0, p0, v1}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    monitor-exit p1
    :try_end_1d
    .catchall {:try_start_15 .. :try_end_1d} :catchall_24

    .line 207
    :try_start_1d
    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->refreshView(Landroid/view/ViewGroup;)V

    .line 208
    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->refreshAll()V
    :try_end_23
    .catchall {:try_start_1d .. :try_end_23} :catchall_27

    goto :goto_28

    .line 206
    :catchall_24
    move-exception p0

    :try_start_25
    monitor-exit p1
    :try_end_26
    .catchall {:try_start_25 .. :try_end_26} :catchall_24

    :try_start_26
    throw p0
    :try_end_27
    .catchall {:try_start_26 .. :try_end_27} :catchall_27

    .line 209
    :catchall_27
    move-exception p0

    :goto_28
    nop

    .line 210
    return-void

    .line 204
    :cond_2a
    :goto_2a
    return-void
.end method

.method private static orderedIds()Ljava/util/List;
    .registers 3
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()",
            "Ljava/util/List<",
            "Ljava/lang/Integer;",
            ">;"
        }
    .end annotation

    .line 407
    invoke-static {}, Landroid/telephony/SubscriptionManager;->getDefaultDataSubscriptionId()I

    move-result v0

    .line 408
    new-instance v1, Ljava/util/ArrayList;

    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {v2}, Ljava/util/Map;->keySet()Ljava/util/Set;

    move-result-object v2

    invoke-direct {v1, v2}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V

    .line 409
    new-instance v2, Lcom/mod/dualsignal/DualSignal$3;

    invoke-direct {v2, v0}, Lcom/mod/dualsignal/DualSignal$3;-><init>(I)V

    invoke-static {v1, v2}, Ljava/util/Collections;->sort(Ljava/util/List;Ljava/util/Comparator;)V

    .line 420
    return-object v1
.end method

.method private static orderedLevels()[I
    .registers 5

    .line 425
    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->orderedIds()Ljava/util/List;

    move-result-object v0

    .line 426
    const/4 v1, 0x2

    new-array v1, v1, [I

    .line 427
    invoke-interface {v0}, Ljava/util/List;->size()I

    move-result v2

    const/4 v3, 0x0

    if-lez v2, :cond_24

    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {v0, v3}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v4

    invoke-interface {v2, v4}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/Integer;

    if-eqz v2, :cond_21

    invoke-virtual {v2}, Ljava/lang/Integer;->intValue()I

    move-result v2

    goto :goto_22

    :cond_21
    move v2, v3

    :goto_22
    aput v2, v1, v3

    .line 428
    :cond_24
    invoke-interface {v0}, Ljava/util/List;->size()I

    move-result v2

    const/4 v4, 0x1

    if-le v2, v4, :cond_3f

    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sLevels:Ljava/util/Map;

    invoke-interface {v0, v4}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v0

    invoke-interface {v2, v0}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/lang/Integer;

    if-eqz v0, :cond_3d

    invoke-virtual {v0}, Ljava/lang/Integer;->intValue()I

    move-result v3

    :cond_3d
    aput v3, v1, v4

    .line 429
    :cond_3f
    return-object v1
.end method

.method private static readEnabled(Landroid/content/ContentResolver;)Z
    .registers 3

    .line 105
    const/4 v0, 0x1

    :try_start_1
    const-string v1, "dual_signal_enable"

    invoke-static {p0, v1, v0}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result p0
    :try_end_7
    .catchall {:try_start_1 .. :try_end_7} :catchall_c

    if-eqz p0, :cond_a

    goto :goto_b

    :cond_a
    const/4 v0, 0x0

    :goto_b
    return v0

    :catchall_c
    move-exception p0

    return v0
.end method

.method public static refreshAll()V
    .registers 2

    .line 266
    sget-object v0, Lcom/mod/dualsignal/DualSignal;->sMain:Landroid/os/Handler;

    sget-object v1, Lcom/mod/dualsignal/DualSignal;->sRefresh:Ljava/lang/Runnable;

    invoke-virtual {v0, v1}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    .line 267
    sget-object v0, Lcom/mod/dualsignal/DualSignal;->sMain:Landroid/os/Handler;

    sget-object v1, Lcom/mod/dualsignal/DualSignal;->sRefresh:Ljava/lang/Runnable;

    invoke-virtual {v0, v1}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    .line 268
    return-void
.end method

.method private static refreshNow()V
    .registers 3

    .line 272
    sget-object v0, Lcom/mod/dualsignal/DualSignal;->LOCK:Ljava/lang/Object;

    monitor-enter v0

    :try_start_3
    new-instance v1, Ljava/util/ArrayList;

    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sViews:Ljava/util/Map;

    invoke-interface {v2}, Ljava/util/Map;->keySet()Ljava/util/Set;

    move-result-object v2

    invoke-direct {v1, v2}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V

    monitor-exit v0
    :try_end_f
    .catchall {:try_start_3 .. :try_end_f} :catchall_27

    .line 273
    invoke-interface {v1}, Ljava/util/List;->iterator()Ljava/util/Iterator;

    move-result-object v0

    :goto_13
    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z

    move-result v1

    if-eqz v1, :cond_26

    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Landroid/view/ViewGroup;

    .line 274
    if-nez v1, :cond_22

    goto :goto_13

    .line 275
    :cond_22
    invoke-static {v1}, Lcom/mod/dualsignal/DualSignal;->refreshView(Landroid/view/ViewGroup;)V

    .line 276
    goto :goto_13

    .line 277
    :cond_26
    return-void

    .line 272
    :catchall_27
    move-exception v1

    :try_start_28
    monitor-exit v0
    :try_end_29
    .catchall {:try_start_28 .. :try_end_29} :catchall_27

    throw v1
.end method

.method private static refreshView(Landroid/view/ViewGroup;)V
    .registers 7

    .line 281
    :try_start_0
    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->isDual()Z

    move-result v0

    .line 285
    sget-object v1, Lcom/mod/dualsignal/DualSignal;->LOCK:Ljava/lang/Object;

    monitor-enter v1
    :try_end_7
    .catchall {:try_start_0 .. :try_end_7} :catchall_9e

    :try_start_7
    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sWantVisible:Ljava/util/Map;

    invoke-interface {v2, p0}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/Boolean;

    monitor-exit v1
    :try_end_10
    .catchall {:try_start_7 .. :try_end_10} :catchall_9b

    .line 286
    const/16 v1, 0x8

    const/4 v3, 0x0

    if-eqz v2, :cond_2f

    .line 287
    :try_start_15
    invoke-virtual {v2}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v2

    if-eqz v2, :cond_25

    if-eqz v0, :cond_23

    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->isPrimary(Landroid/view/ViewGroup;)Z

    move-result v2

    if-eqz v2, :cond_25

    :cond_23
    move v2, v3

    goto :goto_26

    :cond_25
    move v2, v1

    .line 288
    :goto_26
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getVisibility()I

    move-result v4

    if-eq v4, v2, :cond_2f

    invoke-virtual {p0, v2}, Landroid/view/ViewGroup;->setVisibility(I)V

    .line 291
    :cond_2f
    const-string v2, "mobile_signal"

    invoke-static {p0, v2}, Lcom/mod/dualsignal/DualSignal;->findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;

    move-result-object v2

    .line 292
    if-nez v0, :cond_40

    .line 293
    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->teardown(Landroid/view/ViewGroup;)V

    .line 294
    if-eqz v2, :cond_3f

    invoke-virtual {v2, v3}, Landroid/view/View;->setVisibility(I)V

    .line 295
    :cond_3f
    return-void

    .line 297
    :cond_40
    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->ensureContainer(Landroid/view/ViewGroup;)Landroid/view/View;

    move-result-object v0

    .line 298
    if-eqz v0, :cond_49

    invoke-virtual {v0, v3}, Landroid/view/View;->setVisibility(I)V

    .line 299
    :cond_49
    if-eqz v2, :cond_52

    if-eqz v0, :cond_4e

    goto :goto_4f

    :cond_4e
    move v1, v3

    :goto_4f
    invoke-virtual {v2, v1}, Landroid/view/View;->setVisibility(I)V

    .line 300
    :cond_52
    if-nez v0, :cond_55

    return-void

    .line 302
    :cond_55
    sget v1, Lcom/mod/dualsignal/DualSignal;->sIdSlot:I

    invoke-virtual {v0, v1}, Landroid/view/View;->findViewById(I)Landroid/view/View;

    move-result-object v0

    check-cast v0, Landroid/widget/ImageView;

    .line 303
    if-nez v0, :cond_60

    return-void

    .line 306
    :cond_60
    sget-object v1, Lcom/mod/dualsignal/DualSignal;->LOCK:Ljava/lang/Object;

    monitor-enter v1
    :try_end_63
    .catchall {:try_start_15 .. :try_end_63} :catchall_9e

    :try_start_63
    sget-object v2, Lcom/mod/dualsignal/DualSignal;->sDark:Ljava/util/Map;

    invoke-interface {v2, p0}, Ljava/util/Map;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Lcom/mod/dualsignal/DualSignal$Dark;

    monitor-exit v1
    :try_end_6c
    .catchall {:try_start_63 .. :try_end_6c} :catchall_98

    .line 308
    const/4 v1, -0x1

    if-nez v2, :cond_70

    goto :goto_7e

    .line 309
    :cond_70
    :try_start_70
    iget-boolean v4, v2, Lcom/mod/dualsignal/DualSignal$Dark;->useTint:Z

    if-eqz v4, :cond_77

    iget v1, v2, Lcom/mod/dualsignal/DualSignal$Dark;->color:I

    goto :goto_7e

    .line 310
    :cond_77
    iget-boolean v2, v2, Lcom/mod/dualsignal/DualSignal$Dark;->light:Z

    if-eqz v2, :cond_7c

    goto :goto_7e

    :cond_7c
    const/high16 v1, -0x1a000000

    .line 312
    :goto_7e
    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->orderedLevels()[I

    move-result-object v2

    .line 313
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getResources()Landroid/content/res/Resources;

    move-result-object p0

    invoke-static {p0}, Lcom/mod/dualsignal/DualSignal;->iconHeight(Landroid/content/res/Resources;)I

    move-result p0

    .line 314
    new-instance v4, Lcom/mod/dualsignal/DualSignal$BarsDrawable;

    aget v3, v2, v3

    const/4 v5, 0x1

    aget v2, v2, v5

    invoke-direct {v4, v3, v2, v1, p0}, Lcom/mod/dualsignal/DualSignal$BarsDrawable;-><init>(IIII)V

    invoke-virtual {v0, v4}, Landroid/widget/ImageView;->setImageDrawable(Landroid/graphics/drawable/Drawable;)V
    :try_end_97
    .catchall {:try_start_70 .. :try_end_97} :catchall_9e

    goto :goto_9f

    .line 306
    :catchall_98
    move-exception p0

    :try_start_99
    monitor-exit v1
    :try_end_9a
    .catchall {:try_start_99 .. :try_end_9a} :catchall_98

    :try_start_9a
    throw p0
    :try_end_9b
    .catchall {:try_start_9a .. :try_end_9b} :catchall_9e

    .line 285
    :catchall_9b
    move-exception p0

    :try_start_9c
    monitor-exit v1
    :try_end_9d
    .catchall {:try_start_9c .. :try_end_9d} :catchall_9b

    :try_start_9d
    throw p0
    :try_end_9e
    .catchall {:try_start_9d .. :try_end_9e} :catchall_9e

    .line 315
    :catchall_9e
    move-exception p0

    :goto_9f
    nop

    .line 316
    return-void
.end method

.method private static setIntField(Ljava/lang/Object;Ljava/lang/String;I)V
    .registers 4
    .annotation system Ldalvik/annotation/Throws;
        value = {
            Ljava/lang/Exception;
        }
    .end annotation

    .line 549
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v0

    invoke-static {v0, p1}, Lcom/mod/dualsignal/DualSignal;->field(Ljava/lang/Class;Ljava/lang/String;)Ljava/lang/reflect/Field;

    move-result-object p1

    invoke-virtual {p1, p0, p2}, Ljava/lang/reflect/Field;->setInt(Ljava/lang/Object;I)V

    return-void
.end method

.method private static teardown(Landroid/view/ViewGroup;)V
    .registers 10

    .line 320
    const-string v0, "topMargin"

    sget v1, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    if-nez v1, :cond_7

    return-void

    .line 321
    :cond_7
    sget v1, Lcom/mod/dualsignal/DualSignal;->sIdContainer:I

    invoke-virtual {p0, v1}, Landroid/view/ViewGroup;->findViewById(I)Landroid/view/View;

    move-result-object v1

    .line 322
    if-nez v1, :cond_10

    return-void

    .line 323
    :cond_10
    invoke-virtual {v1}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v2

    .line 324
    instance-of v3, v2, Landroid/view/ViewGroup;

    if-eqz v3, :cond_1d

    check-cast v2, Landroid/view/ViewGroup;

    invoke-virtual {v2, v1}, Landroid/view/ViewGroup;->removeView(Landroid/view/View;)V

    .line 326
    :cond_1d
    const-string v1, "mobile_signal_container"

    invoke-static {p0, v1}, Lcom/mod/dualsignal/DualSignal;->findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;

    move-result-object v1

    check-cast v1, Landroid/view/ViewGroup;

    .line 327
    const-string v2, "mobile_signal"

    invoke-static {p0, v2}, Lcom/mod/dualsignal/DualSignal;->findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;

    move-result-object p0

    .line 328
    if-eqz v1, :cond_96

    if-nez p0, :cond_30

    goto :goto_96

    .line 329
    :cond_30
    invoke-virtual {p0}, Landroid/view/View;->getId()I

    move-result p0

    .line 331
    const-string v2, "mobile_type"

    invoke-static {v1, v2}, Lcom/mod/dualsignal/DualSignal;->findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;

    move-result-object v2

    .line 332
    const-string v3, "topToTop"

    const-string v4, "endToStart"

    if-eqz v2, :cond_75

    .line 334
    :try_start_40
    invoke-virtual {v2}, Landroid/view/View;->getLayoutParams()Landroid/view/ViewGroup$LayoutParams;

    move-result-object v5

    .line 335
    invoke-static {v5, v4, p0}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 336
    invoke-static {v5, v3, p0}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 337
    invoke-virtual {v5}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v6

    invoke-static {v6, v0}, Lcom/mod/dualsignal/DualSignal;->field(Ljava/lang/Class;Ljava/lang/String;)Ljava/lang/reflect/Field;

    move-result-object v6

    invoke-virtual {v6, v5}, Ljava/lang/reflect/Field;->getInt(Ljava/lang/Object;)I

    move-result v6

    .line 338
    invoke-virtual {v2}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v7

    invoke-virtual {v7}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v7

    iget v7, v7, Landroid/util/DisplayMetrics;->density:F

    const v8, 0x3fe66666    # 1.8f

    mul-float/2addr v7, v8

    invoke-static {v7}, Ljava/lang/Math;->round(F)I

    move-result v7

    add-int/2addr v6, v7

    invoke-static {v5, v0, v6}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 339
    move-object v0, v5

    check-cast v0, Landroid/view/ViewGroup$LayoutParams;

    invoke-virtual {v2, v5}, Landroid/view/View;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V
    :try_end_72
    .catchall {:try_start_40 .. :try_end_72} :catchall_73

    goto :goto_74

    .line 340
    :catchall_73
    move-exception v0

    :goto_74
    nop

    .line 342
    :cond_75
    const-string v0, "mobile_left_mobile_inout"

    invoke-static {v1, v0}, Lcom/mod/dualsignal/DualSignal;->findByName(Landroid/view/View;Ljava/lang/String;)Landroid/view/View;

    move-result-object v0

    .line 343
    if-eqz v0, :cond_95

    .line 345
    :try_start_7d
    invoke-virtual {v0}, Landroid/view/View;->getLayoutParams()Landroid/view/ViewGroup$LayoutParams;

    move-result-object v1

    .line 346
    invoke-static {v1, v4, p0}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 347
    const-string v2, "bottomToBottom"

    invoke-static {v1, v2, p0}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 348
    invoke-static {v1, v3, p0}, Lcom/mod/dualsignal/DualSignal;->setIntField(Ljava/lang/Object;Ljava/lang/String;I)V

    .line 349
    move-object p0, v1

    check-cast p0, Landroid/view/ViewGroup$LayoutParams;

    invoke-virtual {v0, v1}, Landroid/view/View;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V
    :try_end_92
    .catchall {:try_start_7d .. :try_end_92} :catchall_93

    goto :goto_94

    .line 350
    :catchall_93
    move-exception p0

    :goto_94
    nop

    .line 352
    :cond_95
    return-void

    .line 328
    :cond_96
    :goto_96
    return-void
.end method
