.class final Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;
.super Landroid/view/View;
.source "UrHeroBgView.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/android/settings/device/UrHeroBgView;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x1a
    name = "ScrimOverlayView"
.end annotation


# instance fields
.field private darkMode:Z

.field private final glowPaint:Landroid/graphics/Paint;

.field private lastH:I

.field private lastW:I

.field private pageBgColor:I

.field private final scrimPaint:Landroid/graphics/Paint;


# direct methods
.method constructor <init>(Landroid/content/Context;)V
    .registers 3

    .line 408
    invoke-direct {p0, p1}, Landroid/view/View;-><init>(Landroid/content/Context;)V

    .line 400
    new-instance p1, Landroid/graphics/Paint;

    const/4 v0, 0x1

    invoke-direct {p1, v0}, Landroid/graphics/Paint;-><init>(I)V

    iput-object p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->glowPaint:Landroid/graphics/Paint;

    .line 401
    new-instance p1, Landroid/graphics/Paint;

    invoke-direct {p1, v0}, Landroid/graphics/Paint;-><init>(I)V

    iput-object p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->scrimPaint:Landroid/graphics/Paint;

    .line 403
    const/high16 p1, -0x1000000

    iput p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->pageBgColor:I

    .line 409
    return-void
.end method

.method private rebuildShaders(II)V
    .registers 14

    .line 420
    iput p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->lastW:I

    .line 421
    iput p2, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->lastH:I

    .line 422
    if-lez p1, :cond_121

    if-gtz p2, :cond_a

    goto/16 :goto_121

    .line 425
    :cond_a
    int-to-float v0, p1

    const/high16 v1, 0x3f000000    # 0.5f

    mul-float v3, v0, v1

    .line 426
    iget-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->darkMode:Z

    if-eqz v0, :cond_18

    int-to-float v0, p2

    const v1, 0x3eb851ec    # 0.36f

    goto :goto_1c

    :cond_18
    int-to-float v0, p2

    const v1, 0x3e75c28f    # 0.24f

    :goto_1c
    mul-float/2addr v0, v1

    move v4, v0

    .line 427
    invoke-static {p1, p2}, Ljava/lang/Math;->max(II)I

    move-result p1

    int-to-float p1, p1

    iget-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->darkMode:Z

    if-eqz v0, :cond_2b

    const v0, 0x3f47ae14    # 0.78f

    goto :goto_2e

    :cond_2b
    const v0, 0x3f3851ec    # 0.72f

    :goto_2e
    mul-float v5, p1, v0

    .line 429
    iget-boolean p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->darkMode:Z

    const/4 v0, 0x3

    const/4 v1, 0x0

    if-eqz p1, :cond_9d

    .line 431
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->glowPaint:Landroid/graphics/Paint;

    new-instance v2, Landroid/graphics/RadialGradient;

    .line 434
    const/16 v6, 0x73

    const/16 v7, 0x8b

    const/16 v8, 0x5c

    const/16 v9, 0xf6

    invoke-static {v6, v7, v8, v9}, Landroid/graphics/Color;->argb(IIII)I

    move-result v6

    .line 435
    const/16 v7, 0x41

    const/16 v8, 0x6d

    const/16 v9, 0x28

    const/16 v10, 0xd9

    invoke-static {v7, v8, v9, v10}, Landroid/graphics/Color;->argb(IIII)I

    move-result v7

    filled-new-array {v6, v7, v1}, [I

    move-result-object v6

    new-array v7, v0, [F

    fill-array-data v7, :array_122

    sget-object v8, Landroid/graphics/Shader$TileMode;->CLAMP:Landroid/graphics/Shader$TileMode;

    invoke-direct/range {v2 .. v8}, Landroid/graphics/RadialGradient;-><init>(FFF[I[FLandroid/graphics/Shader$TileMode;)V

    .line 431
    invoke-virtual {p1, v2}, Landroid/graphics/Paint;->setShader(Landroid/graphics/Shader;)Landroid/graphics/Shader;

    .line 441
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->scrimPaint:Landroid/graphics/Paint;

    new-instance v0, Landroid/graphics/LinearGradient;

    int-to-float v4, p2

    .line 444
    const-string p2, "#40120B26"

    invoke-static {p2}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result p2

    .line 445
    const-string v1, "#00120B26"

    invoke-static {v1}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v1

    .line 446
    const-string v2, "#480D081C"

    invoke-static {v2}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v2

    .line 447
    const-string v3, "#DC05030A"

    invoke-static {v3}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v3

    .line 448
    const-string v5, "#FF000000"

    invoke-static {v5}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v5

    filled-new-array {p2, v1, v2, v3, v5}, [I

    move-result-object v5

    const/4 p2, 0x5

    new-array v6, p2, [F

    fill-array-data v6, :array_12c

    sget-object v7, Landroid/graphics/Shader$TileMode;->CLAMP:Landroid/graphics/Shader$TileMode;

    const/4 v1, 0x0

    const/4 v2, 0x0

    const/4 v3, 0x0

    invoke-direct/range {v0 .. v7}, Landroid/graphics/LinearGradient;-><init>(FFFF[I[FLandroid/graphics/Shader$TileMode;)V

    .line 441
    invoke-virtual {p1, v0}, Landroid/graphics/Paint;->setShader(Landroid/graphics/Shader;)Landroid/graphics/Shader;

    goto/16 :goto_120

    .line 455
    :cond_9d
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->glowPaint:Landroid/graphics/Paint;

    new-instance v2, Landroid/graphics/RadialGradient;

    .line 458
    const/16 v6, 0x80

    const/16 v7, 0x93

    const/16 v8, 0xc5

    const/16 v9, 0xfd

    invoke-static {v6, v7, v8, v9}, Landroid/graphics/Color;->argb(IIII)I

    move-result v6

    .line 459
    const/16 v7, 0x48

    const/16 v8, 0xbf

    const/16 v9, 0xdb

    const/16 v10, 0xfe

    invoke-static {v7, v8, v9, v10}, Landroid/graphics/Color;->argb(IIII)I

    move-result v7

    filled-new-array {v6, v7, v1}, [I

    move-result-object v6

    new-array v7, v0, [F

    fill-array-data v7, :array_13a

    sget-object v8, Landroid/graphics/Shader$TileMode;->CLAMP:Landroid/graphics/Shader$TileMode;

    invoke-direct/range {v2 .. v8}, Landroid/graphics/RadialGradient;-><init>(FFF[I[FLandroid/graphics/Shader$TileMode;)V

    .line 455
    invoke-virtual {p1, v2}, Landroid/graphics/Paint;->setShader(Landroid/graphics/Shader;)Landroid/graphics/Shader;

    .line 465
    iget p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->pageBgColor:I

    invoke-static {p1}, Landroid/graphics/Color;->red(I)I

    move-result p1

    iget v0, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->pageBgColor:I

    invoke-static {v0}, Landroid/graphics/Color;->green(I)I

    move-result v0

    iget v2, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->pageBgColor:I

    invoke-static {v2}, Landroid/graphics/Color;->blue(I)I

    move-result v2

    invoke-static {v1, p1, v0, v2}, Landroid/graphics/Color;->argb(IIII)I

    move-result p1

    .line 466
    iget v0, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->pageBgColor:I

    invoke-static {v0}, Landroid/graphics/Color;->red(I)I

    move-result v0

    iget v1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->pageBgColor:I

    invoke-static {v1}, Landroid/graphics/Color;->green(I)I

    move-result v1

    iget v2, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->pageBgColor:I

    invoke-static {v2}, Landroid/graphics/Color;->blue(I)I

    move-result v2

    const/16 v3, 0xb9

    invoke-static {v3, v0, v1, v2}, Landroid/graphics/Color;->argb(IIII)I

    move-result v0

    .line 467
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->scrimPaint:Landroid/graphics/Paint;

    new-instance v2, Landroid/graphics/LinearGradient;

    int-to-float v6, p2

    .line 470
    const/16 p2, 0x5f

    const/16 v3, 0xe0

    const/16 v4, 0xf0

    const/16 v5, 0xff

    invoke-static {p2, v3, v4, v5}, Landroid/graphics/Color;->argb(IIII)I

    move-result p2

    iget v3, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->pageBgColor:I

    filled-new-array {p2, p1, v0, v3}, [I

    move-result-object v7

    const/4 p1, 0x4

    new-array v8, p1, [F

    fill-array-data v8, :array_144

    sget-object v9, Landroid/graphics/Shader$TileMode;->CLAMP:Landroid/graphics/Shader$TileMode;

    const/4 v3, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    invoke-direct/range {v2 .. v9}, Landroid/graphics/LinearGradient;-><init>(FFFF[I[FLandroid/graphics/Shader$TileMode;)V

    .line 467
    invoke-virtual {v1, v2}, Landroid/graphics/Paint;->setShader(Landroid/graphics/Shader;)Landroid/graphics/Shader;

    .line 479
    :goto_120
    return-void

    .line 423
    :cond_121
    :goto_121
    return-void

    :array_122
    .array-data 4
        0x0
        0x3f051eb8    # 0.52f
        0x3f800000    # 1.0f
    .end array-data

    :array_12c
    .array-data 4
        0x0
        0x3f000000    # 0.5f
        0x3f3851ec    # 0.72f
        0x3f6147ae    # 0.88f
        0x3f800000    # 1.0f
    .end array-data

    :array_13a
    .array-data 4
        0x0
        0x3f051eb8    # 0.52f
        0x3f800000    # 1.0f
    .end array-data

    :array_144
    .array-data 4
        0x0
        0x3eae147b    # 0.34f
        0x3f3851ec    # 0.72f
        0x3f800000    # 1.0f
    .end array-data
.end method


# virtual methods
.method protected onDraw(Landroid/graphics/Canvas;)V
    .registers 11

    .line 489
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->getWidth()I

    move-result v0

    .line 490
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->getHeight()I

    move-result v1

    .line 491
    if-lez v0, :cond_28

    if-gtz v1, :cond_d

    goto :goto_28

    .line 494
    :cond_d
    iget v2, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->lastW:I

    if-ne v0, v2, :cond_15

    iget v2, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->lastH:I

    if-eq v1, v2, :cond_18

    .line 495
    :cond_15
    invoke-direct {p0, v0, v1}, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->rebuildShaders(II)V

    .line 497
    :cond_18
    int-to-float v6, v0

    int-to-float v7, v1

    iget-object v8, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->glowPaint:Landroid/graphics/Paint;

    const/4 v4, 0x0

    const/4 v5, 0x0

    move-object v3, p1

    invoke-virtual/range {v3 .. v8}, Landroid/graphics/Canvas;->drawRect(FFFFLandroid/graphics/Paint;)V

    .line 498
    iget-object v8, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->scrimPaint:Landroid/graphics/Paint;

    invoke-virtual/range {v3 .. v8}, Landroid/graphics/Canvas;->drawRect(FFFFLandroid/graphics/Paint;)V

    .line 499
    return-void

    .line 492
    :cond_28
    :goto_28
    return-void
.end method

.method protected onSizeChanged(IIII)V
    .registers 5

    .line 483
    invoke-super {p0, p1, p2, p3, p4}, Landroid/view/View;->onSizeChanged(IIII)V

    .line 484
    invoke-direct {p0, p1, p2}, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->rebuildShaders(II)V

    .line 485
    return-void
.end method

.method updatePalette(ZI)V
    .registers 3

    .line 412
    iput-boolean p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->darkMode:Z

    .line 413
    iput p2, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->pageBgColor:I

    .line 414
    const/4 p1, 0x0

    iput p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->lastW:I

    .line 415
    iput p1, p0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->lastH:I

    .line 416
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->invalidate()V

    .line 417
    return-void
.end method
