.class final Lcom/mod/dualsignal/DualSignal$BarsDrawable;
.super Landroid/graphics/drawable/Drawable;
.source "DualSignal.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/mod/dualsignal/DualSignal;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x1a
    name = "BarsDrawable"
.end annotation


# static fields
.field private static final BOTTOM_H:F = 1.2f

.field private static final GAP_X:F = 0.75f

.field private static final GAP_Y:F = 0.5f

.field private static final OFFSET_Y_DP:F = -0.2f

.field private static final PAD:F = 0.13f

.field private static final TOP_H:[F

.field private static final U:F = 0.127f


# instance fields
.field private alpha:I

.field private final bottom:I

.field private final color:I

.field private final paint:Landroid/graphics/Paint;

.field private final r:Landroid/graphics/RectF;

.field private final size:I

.field private final top:I


# direct methods
.method static constructor <clinit>()V
    .registers 1

    .line 466
    const/4 v0, 0x4

    new-array v0, v0, [F

    fill-array-data v0, :array_a

    sput-object v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->TOP_H:[F

    return-void

    nop

    :array_a
    .array-data 4
        0x3fb00000    # 1.375f
        0x40080000    # 2.125f
        0x40300000    # 2.75f
        0x40600000    # 3.5f
    .end array-data
.end method

.method constructor <init>(IIII)V
    .registers 7

    .line 456
    invoke-direct {p0}, Landroid/graphics/drawable/Drawable;-><init>()V

    .line 452
    new-instance v0, Landroid/graphics/Paint;

    const/4 v1, 0x1

    invoke-direct {v0, v1}, Landroid/graphics/Paint;-><init>(I)V

    iput-object v0, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->paint:Landroid/graphics/Paint;

    .line 453
    new-instance v0, Landroid/graphics/RectF;

    invoke-direct {v0}, Landroid/graphics/RectF;-><init>()V

    iput-object v0, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->r:Landroid/graphics/RectF;

    .line 454
    const/16 v0, 0xff

    iput v0, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->alpha:I

    .line 457
    iput p1, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->top:I

    iput p2, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->bottom:I

    iput p3, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->color:I

    iput p4, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->size:I

    .line 458
    return-void
.end method

.method private static bars(I)I
    .registers 2

    .line 505
    const/4 v0, 0x3

    if-lt p0, v0, :cond_5

    add-int/lit8 p0, p0, -0x1

    .line 506
    :cond_5
    if-gez p0, :cond_9

    const/4 p0, 0x0

    goto :goto_d

    :cond_9
    const/4 v0, 0x4

    if-le p0, v0, :cond_d

    move p0, v0

    :cond_d
    :goto_d
    return p0
.end method

.method private c(Landroid/graphics/Canvas;F)V
    .registers 5

    .line 501
    iget-object v0, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->r:Landroid/graphics/RectF;

    iget-object v1, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->paint:Landroid/graphics/Paint;

    invoke-virtual {p1, v0, p2, p2, v1}, Landroid/graphics/Canvas;->drawRoundRect(Landroid/graphics/RectF;FFLandroid/graphics/Paint;)V

    return-void
.end method


# virtual methods
.method public draw(Landroid/graphics/Canvas;)V
    .registers 19

    .line 475
    move-object/from16 v0, p0

    move-object/from16 v1, p1

    invoke-virtual {v0}, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->getBounds()Landroid/graphics/Rect;

    move-result-object v2

    .line 476
    invoke-virtual {v2}, Landroid/graphics/Rect;->height()I

    move-result v3

    int-to-float v3, v3

    invoke-virtual {v2}, Landroid/graphics/Rect;->width()I

    move-result v4

    int-to-float v4, v4

    .line 477
    const/4 v5, 0x0

    cmpg-float v6, v3, v5

    if-lez v6, :cond_c2

    cmpg-float v5, v4, v5

    if-gtz v5, :cond_1d

    goto/16 :goto_c2

    .line 478
    :cond_1d
    iget v5, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->size:I

    int-to-float v5, v5

    const v6, 0x3e020c4a    # 0.127f

    mul-float/2addr v5, v6

    .line 479
    sget-object v6, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->TOP_H:[F

    const/4 v7, 0x3

    aget v6, v6, v7

    const/high16 v8, 0x3f000000    # 0.5f

    add-float/2addr v6, v8

    const v9, 0x3f99999a    # 1.2f

    add-float/2addr v6, v9

    mul-float/2addr v6, v5

    .line 480
    const/high16 v10, 0x40c80000    # 6.25f

    mul-float/2addr v10, v5

    .line 481
    iget v11, v2, Landroid/graphics/Rect;->top:I

    int-to-float v11, v11

    sub-float/2addr v3, v6

    const/high16 v6, 0x40000000    # 2.0f

    div-float/2addr v3, v6

    add-float/2addr v11, v3

    iget v3, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->size:I

    int-to-float v3, v3

    const v12, -0x41b33333    # -0.2f

    mul-float/2addr v3, v12

    const/high16 v12, 0x41a00000    # 20.0f

    div-float/2addr v3, v12

    add-float/2addr v11, v3

    .line 482
    iget v2, v2, Landroid/graphics/Rect;->left:I

    int-to-float v2, v2

    sub-float/2addr v4, v10

    div-float/2addr v4, v6

    add-float/2addr v2, v4

    .line 483
    const v3, 0x3e99999a    # 0.3f

    mul-float/2addr v3, v5

    .line 484
    sget-object v4, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->TOP_H:[F

    aget v4, v4, v7

    mul-float/2addr v4, v5

    add-float/2addr v11, v4

    .line 485
    mul-float/2addr v8, v5

    add-float/2addr v8, v11

    .line 487
    iget v4, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->color:I

    ushr-int/lit8 v4, v4, 0x18

    iget v6, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->alpha:I

    mul-int/2addr v4, v6

    div-int/lit16 v4, v4, 0xff

    .line 488
    iget v6, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->color:I

    const v7, 0xffffff

    and-int/2addr v6, v7

    .line 489
    iget v7, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->top:I

    invoke-static {v7}, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->bars(I)I

    move-result v7

    iget v10, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->bottom:I

    invoke-static {v10}, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->bars(I)I

    move-result v10

    .line 490
    const/4 v12, 0x0

    :goto_75
    const/4 v13, 0x4

    if-ge v12, v13, :cond_c1

    .line 491
    int-to-float v13, v12

    mul-float/2addr v13, v5

    const/high16 v14, 0x3fe00000    # 1.75f

    mul-float/2addr v13, v14

    add-float/2addr v13, v2

    .line 492
    iget-object v14, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->r:Landroid/graphics/RectF;

    sget-object v15, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->TOP_H:[F

    aget v15, v15, v12

    mul-float/2addr v15, v5

    sub-float v15, v11, v15

    move/from16 v16, v9

    add-float v9, v13, v5

    invoke-virtual {v14, v13, v15, v9, v11}, Landroid/graphics/RectF;->set(FFFF)V

    .line 493
    iget-object v14, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->paint:Landroid/graphics/Paint;

    if-ge v12, v7, :cond_94

    move v15, v4

    goto :goto_98

    :cond_94
    mul-int/lit8 v15, v4, 0x26

    div-int/lit8 v15, v15, 0x64

    :goto_98
    shl-int/lit8 v15, v15, 0x18

    or-int/2addr v15, v6

    invoke-virtual {v14, v15}, Landroid/graphics/Paint;->setColor(I)V

    .line 494
    invoke-direct {v0, v1, v3}, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->c(Landroid/graphics/Canvas;F)V

    .line 495
    iget-object v14, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->r:Landroid/graphics/RectF;

    mul-float v15, v5, v16

    add-float/2addr v15, v8

    invoke-virtual {v14, v13, v8, v9, v15}, Landroid/graphics/RectF;->set(FFFF)V

    .line 496
    iget-object v9, v0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->paint:Landroid/graphics/Paint;

    if-ge v12, v10, :cond_af

    move v13, v4

    goto :goto_b3

    :cond_af
    mul-int/lit8 v13, v4, 0x26

    div-int/lit8 v13, v13, 0x64

    :goto_b3
    shl-int/lit8 v13, v13, 0x18

    or-int/2addr v13, v6

    invoke-virtual {v9, v13}, Landroid/graphics/Paint;->setColor(I)V

    .line 497
    invoke-direct {v0, v1, v3}, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->c(Landroid/graphics/Canvas;F)V

    .line 490
    add-int/lit8 v12, v12, 0x1

    move/from16 v9, v16

    goto :goto_75

    .line 499
    :cond_c1
    return-void

    .line 477
    :cond_c2
    :goto_c2
    return-void
.end method

.method public getIntrinsicHeight()I
    .registers 2

    .line 471
    iget v0, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->size:I

    return v0
.end method

.method public getIntrinsicWidth()I
    .registers 3

    .line 472
    iget v0, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->size:I

    int-to-float v0, v0

    const v1, 0x3f86e148

    mul-float/2addr v0, v1

    invoke-static {v0}, Ljava/lang/Math;->round(F)I

    move-result v0

    return v0
.end method

.method public getOpacity()I
    .registers 2

    .line 511
    const/4 v0, -0x3

    return v0
.end method

.method public setAlpha(I)V
    .registers 2

    .line 509
    iput p1, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->alpha:I

    invoke-virtual {p0}, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->invalidateSelf()V

    return-void
.end method

.method public setColorFilter(Landroid/graphics/ColorFilter;)V
    .registers 3

    .line 510
    iget-object v0, p0, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->paint:Landroid/graphics/Paint;

    invoke-virtual {v0, p1}, Landroid/graphics/Paint;->setColorFilter(Landroid/graphics/ColorFilter;)Landroid/graphics/ColorFilter;

    invoke-virtual {p0}, Lcom/mod/dualsignal/DualSignal$BarsDrawable;->invalidateSelf()V

    return-void
.end method
