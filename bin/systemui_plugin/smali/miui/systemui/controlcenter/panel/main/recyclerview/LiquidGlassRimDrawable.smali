.class public final Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;
.super Landroid/graphics/drawable/Drawable;
.source "LiquidGlassRimDrawable.java"


# instance fields
.field private final mBorderRect:Landroid/graphics/RectF;

.field private mRadius:F

.field private final mSheenPaint:Landroid/graphics/Paint;

.field private final mSheenRect:Landroid/graphics/RectF;

.field private final mStrokePaint:Landroid/graphics/Paint;

.field private final mStrokeWidth:F


# direct methods
.method public constructor <init>(Landroid/content/Context;F)V
    .locals 3

    invoke-direct {p0}, Landroid/graphics/drawable/Drawable;-><init>()V

    iput p2, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mRadius:F

    invoke-virtual {p1}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    iget v0, v0, Landroid/util/DisplayMetrics;->density:F

    const v1, 0x3fa00000    # 1.25f

    mul-float/2addr v0, v1

    iput v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mStrokeWidth:F

    const/4 v2, 0x1

    new-instance v1, Landroid/graphics/Paint;

    invoke-direct {v1, v2}, Landroid/graphics/Paint;-><init>(I)V

    sget-object p1, Landroid/graphics/Paint$Style;->STROKE:Landroid/graphics/Paint$Style;

    invoke-virtual {v1, p1}, Landroid/graphics/Paint;->setStyle(Landroid/graphics/Paint$Style;)V

    invoke-virtual {v1, v0}, Landroid/graphics/Paint;->setStrokeWidth(F)V

    iput-object v1, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mStrokePaint:Landroid/graphics/Paint;

    new-instance v1, Landroid/graphics/Paint;

    invoke-direct {v1, v2}, Landroid/graphics/Paint;-><init>(I)V

    sget-object p1, Landroid/graphics/Paint$Style;->FILL:Landroid/graphics/Paint$Style;

    invoke-virtual {v1, p1}, Landroid/graphics/Paint;->setStyle(Landroid/graphics/Paint$Style;)V

    iput-object v1, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mSheenPaint:Landroid/graphics/Paint;

    new-instance v0, Landroid/graphics/RectF;

    invoke-direct {v0}, Landroid/graphics/RectF;-><init>()V

    iput-object v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mBorderRect:Landroid/graphics/RectF;

    new-instance v0, Landroid/graphics/RectF;

    invoke-direct {v0}, Landroid/graphics/RectF;-><init>()V

    iput-object v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mSheenRect:Landroid/graphics/RectF;

    return-void
.end method


# virtual methods
.method public draw(Landroid/graphics/Canvas;)V
    .locals 5

    invoke-virtual {p0}, Landroid/graphics/drawable/Drawable;->getBounds()Landroid/graphics/Rect;

    move-result-object v0

    invoke-virtual {v0}, Landroid/graphics/Rect;->width()I

    move-result v1

    invoke-virtual {v0}, Landroid/graphics/Rect;->height()I

    move-result v0

    if-lez v1, :cond_2

    if-gtz v0, :cond_0

    goto :goto_1

    :cond_0
    iget v2, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mRadius:F

    const/4 v3, 0x0

    cmpl-float v4, v2, v3

    if-gtz v4, :cond_1

    invoke-static {v1, v0}, Ljava/lang/Math;->min(II)I

    move-result v0

    int-to-float v0, v0

    const/high16 v1, 0x3f000000    # 0.5f

    mul-float v2, v0, v1

    :cond_1
    iget-object v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mSheenRect:Landroid/graphics/RectF;

    iget-object v1, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mSheenPaint:Landroid/graphics/Paint;

    invoke-virtual {p1, v0, v2, v2, v1}, Landroid/graphics/Canvas;->drawRoundRect(Landroid/graphics/RectF;FFLandroid/graphics/Paint;)V

    iget v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mStrokeWidth:F

    const/high16 v1, 0x3f000000    # 0.5f

    mul-float/2addr v0, v1

    sub-float/2addr v2, v0

    invoke-static {v3, v2}, Ljava/lang/Math;->max(FF)F

    move-result v0

    iget-object v1, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mBorderRect:Landroid/graphics/RectF;

    iget-object v2, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mStrokePaint:Landroid/graphics/Paint;

    invoke-virtual {p1, v1, v0, v0, v2}, Landroid/graphics/Canvas;->drawRoundRect(Landroid/graphics/RectF;FFLandroid/graphics/Paint;)V

    :cond_2
    :goto_1
    return-void
.end method

.method public getOpacity()I
    .locals 1

    const/4 v0, -0x3

    return v0
.end method

.method protected onBoundsChange(Landroid/graphics/Rect;)V
    .locals 14

    invoke-super {p0, p1}, Landroid/graphics/drawable/Drawable;->onBoundsChange(Landroid/graphics/Rect;)V

    invoke-virtual {p1}, Landroid/graphics/Rect;->width()I

    move-result v0

    invoke-virtual {p1}, Landroid/graphics/Rect;->height()I

    move-result v1

    if-lez v0, :cond_1

    if-gtz v1, :cond_0

    goto :goto_0

    :cond_0
    iget v2, p1, Landroid/graphics/Rect;->left:I

    int-to-float v2, v2

    iget v3, p1, Landroid/graphics/Rect;->top:I

    int-to-float v3, v3

    iget v4, p1, Landroid/graphics/Rect;->right:I

    int-to-float v4, v4

    iget v5, p1, Landroid/graphics/Rect;->bottom:I

    int-to-float v5, v5

    iget v6, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mStrokeWidth:F

    const/high16 v7, 0x3f000000    # 0.5f

    mul-float/2addr v6, v7

    iget-object v7, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mBorderRect:Landroid/graphics/RectF;

    add-float v8, v2, v6

    add-float v9, v3, v6

    sub-float v10, v4, v6

    sub-float v11, v5, v6

    invoke-virtual {v7, v8, v9, v10, v11}, Landroid/graphics/RectF;->set(FFFF)V

    iget-object v7, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mSheenRect:Landroid/graphics/RectF;

    invoke-virtual {v7, v2, v3, v4, v5}, Landroid/graphics/RectF;->set(FFFF)V

    const/4 v0, 0x3

    new-array v11, v0, [I

    fill-array-data v11, :array_0

    new-array v12, v0, [F

    fill-array-data v12, :array_1

    sget-object v13, Landroid/graphics/Shader$TileMode;->CLAMP:Landroid/graphics/Shader$TileMode;

    new-instance v6, Landroid/graphics/LinearGradient;

    move v7, v2

    move v8, v3

    move v9, v4

    move v10, v5

    invoke-direct/range {v6 .. v13}, Landroid/graphics/LinearGradient;-><init>(FFFF[I[FLandroid/graphics/Shader$TileMode;)V

    iget-object v7, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mStrokePaint:Landroid/graphics/Paint;

    invoke-virtual {v7, v6}, Landroid/graphics/Paint;->setShader(Landroid/graphics/Shader;)Landroid/graphics/Shader;

    new-array v11, v0, [I

    fill-array-data v11, :array_2

    new-array v12, v0, [F

    fill-array-data v12, :array_3

    int-to-float v1, v1

    const v6, 0x3ed70a3d    # 0.42f

    mul-float/2addr v1, v6

    add-float v10, v3, v1

    new-instance v6, Landroid/graphics/LinearGradient;

    move v7, v2

    move v8, v3

    move v9, v2

    invoke-direct/range {v6 .. v13}, Landroid/graphics/LinearGradient;-><init>(FFFF[I[FLandroid/graphics/Shader$TileMode;)V

    iget-object v7, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mSheenPaint:Landroid/graphics/Paint;

    invoke-virtual {v7, v6}, Landroid/graphics/Paint;->setShader(Landroid/graphics/Shader;)Landroid/graphics/Shader;

    :cond_1
    :goto_0
    return-void

    nop

    :array_0
    .array-data 4
        0x78ffffff
        0x16ffffff
        0x4cffffff
    .end array-data

    :array_1
    .array-data 4
        0x0
        0x3ef5c28f    # 0.48f
        0x3f800000    # 1.0f
    .end array-data

    :array_2
    .array-data 4
        0x1cffffff
        0x5ffffff
        0xffffff
    .end array-data

    :array_3
    .array-data 4
        0x0
        0x3f0ccccd    # 0.55f
        0x3f800000    # 1.0f
    .end array-data
.end method

.method public setAlpha(I)V
    .locals 1

    iget-object v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mStrokePaint:Landroid/graphics/Paint;

    invoke-virtual {v0, p1}, Landroid/graphics/Paint;->setAlpha(I)V

    iget-object v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mSheenPaint:Landroid/graphics/Paint;

    invoke-virtual {v0, p1}, Landroid/graphics/Paint;->setAlpha(I)V

    invoke-virtual {p0}, Landroid/graphics/drawable/Drawable;->invalidateSelf()V

    return-void
.end method

.method public setColorFilter(Landroid/graphics/ColorFilter;)V
    .locals 1

    iget-object v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mStrokePaint:Landroid/graphics/Paint;

    invoke-virtual {v0, p1}, Landroid/graphics/Paint;->setColorFilter(Landroid/graphics/ColorFilter;)Landroid/graphics/ColorFilter;

    iget-object v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mSheenPaint:Landroid/graphics/Paint;

    invoke-virtual {v0, p1}, Landroid/graphics/Paint;->setColorFilter(Landroid/graphics/ColorFilter;)Landroid/graphics/ColorFilter;

    invoke-virtual {p0}, Landroid/graphics/drawable/Drawable;->invalidateSelf()V

    return-void
.end method

.method public setRadius(F)V
    .locals 1

    iget v0, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mRadius:F

    cmpl-float v0, v0, p1

    if-eqz v0, :cond_0

    iput p1, p0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->mRadius:F

    invoke-virtual {p0}, Landroid/graphics/drawable/Drawable;->invalidateSelf()V

    :cond_0
    return-void
.end method
