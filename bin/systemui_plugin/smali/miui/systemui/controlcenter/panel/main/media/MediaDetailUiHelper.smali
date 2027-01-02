.class public final Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;
.super Ljava/lang/Object;
.source "MediaDetailUiHelper.java"


# static fields
.field private static sSelectedDeviceToken:Lmiuix/theme/token/ColorBlendToken;


# direct methods
.method public constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method private static createPlayPillDrawable(F)Landroid/graphics/drawable/GradientDrawable;
    .locals 3

    new-instance v0, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v0}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    const/4 v1, 0x1

    invoke-virtual {v0, v1}, Landroid/graphics/drawable/GradientDrawable;->setShape(I)V

    const v2, 0x2cffffff

    invoke-virtual {v0, v2}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    const v2, 0x3f8ccccd    # 1.1f

    mul-float/2addr p0, v2

    float-to-int p0, p0

    if-ge p0, v1, :cond_0

    move p0, v1

    :cond_0
    const v1, 0x5cffffff

    invoke-virtual {v0, p0, v1}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    return-object v0
.end method

.method public static drawSquigglySeekBar(Lcom/android/systemui/MiPlaySeekBar;Landroid/graphics/Canvas;)Z
    .locals 14

    const/4 v0, 0x0

    if-eqz p0, :cond_a

    if-nez p1, :cond_0

    goto/16 :goto_6

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/view/View;->getContext()Landroid/content/Context;

    move-result-object v1

    invoke-static {v1}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v1

    if-nez v1, :cond_1

    return v0

    :cond_1
    invoke-virtual {p0}, Landroid/view/View;->getWidth()I

    move-result v1

    invoke-virtual {p0}, Landroid/view/View;->getHeight()I

    move-result v2

    const/4 v3, 0x1

    if-lez v1, :cond_9

    if-gtz v2, :cond_2

    goto/16 :goto_5

    :cond_2
    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v4

    invoke-virtual {v4}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v4

    iget v4, v4, Landroid/util/DisplayMetrics;->density:F

    const/high16 v5, 0x41000000    # 8.0f

    mul-float/2addr v5, v4

    int-to-float v1, v1

    sub-float v6, v1, v5

    int-to-float v1, v2

    const/high16 v2, 0x3f000000    # 0.5f

    mul-float v13, v1, v2

    invoke-virtual {p0}, Landroid/widget/SeekBar;->getMax()I

    move-result v1

    invoke-virtual {p0}, Landroid/widget/SeekBar;->getProgress()I

    move-result v2

    const/4 v8, 0x0

    if-lez v1, :cond_3

    int-to-float v2, v2

    int-to-float v1, v1

    div-float/2addr v2, v1

    goto :goto_0

    :cond_3
    move v2, v8

    :goto_0
    cmpg-float v1, v2, v8

    if-gez v1, :cond_4

    move v2, v8

    :cond_4
    const/high16 v1, 0x3f800000    # 1.0f

    cmpl-float v8, v2, v1

    if-lez v8, :cond_5

    move v2, v1

    :cond_5
    sub-float v1, v6, v5

    mul-float/2addr v1, v2

    add-float v8, v5, v1

    new-instance v9, Landroid/graphics/Paint;

    invoke-direct {v9, v3}, Landroid/graphics/Paint;-><init>(I)V

    sget-object v1, Landroid/graphics/Paint$Style;->STROKE:Landroid/graphics/Paint$Style;

    invoke-virtual {v9, v1}, Landroid/graphics/Paint;->setStyle(Landroid/graphics/Paint$Style;)V

    sget-object v1, Landroid/graphics/Paint$Cap;->ROUND:Landroid/graphics/Paint$Cap;

    invoke-virtual {v9, v1}, Landroid/graphics/Paint;->setStrokeCap(Landroid/graphics/Paint$Cap;)V

    sget-object v1, Landroid/graphics/Paint$Join;->ROUND:Landroid/graphics/Paint$Join;

    invoke-virtual {v9, v1}, Landroid/graphics/Paint;->setStrokeJoin(Landroid/graphics/Paint$Join;)V

    const/high16 v1, 0x40400000    # 3.0f

    mul-float/2addr v1, v4

    invoke-virtual {v9, v1}, Landroid/graphics/Paint;->setStrokeWidth(F)V

    const v1, 0x42ffffff

    invoke-virtual {v9, v1}, Landroid/graphics/Paint;->setColor(I)V

    move-object v1, p1

    move v2, v8

    move v3, v13

    move v10, v4

    move v4, v6

    move v11, v5

    move v5, v13

    move-object v6, v9

    invoke-virtual/range {v1 .. v6}, Landroid/graphics/Canvas;->drawLine(FFFFLandroid/graphics/Paint;)V

    const/4 v1, -0x1

    invoke-virtual {v9, v1}, Landroid/graphics/Paint;->setColor(I)V

    sget-object v1, Lcom/android/systemui/MiPlayDetailViewModel;->INSTANCE:Lcom/android/systemui/MiPlayDetailViewModel;

    invoke-virtual {v1}, Lcom/android/systemui/MiPlayDetailViewModel;->isLocalPlaying()Z

    move-result v1

    sub-float v2, v8, v11

    const/high16 v3, 0x40c00000    # 6.0f

    mul-float/2addr v3, v10

    if-eqz v1, :cond_7

    cmpl-float v1, v2, v3

    if-lez v1, :cond_7

    new-instance v1, Landroid/graphics/Path;

    invoke-direct {v1}, Landroid/graphics/Path;-><init>()V

    const/high16 v2, 0x41900000    # 18.0f

    mul-float/2addr v2, v10

    const v3, 0x40c90fdb

    div-float/2addr v3, v2

    const v2, 0x40266666    # 2.6f

    mul-float/2addr v2, v10

    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J

    move-result-wide v4

    const-wide/32 v6, 0x186a0

    rem-long/2addr v4, v6

    long-to-float v4, v4

    const v5, 0x3bb43958    # 0.0055f

    mul-float/2addr v4, v5

    invoke-virtual {v1, v11, v13}, Landroid/graphics/Path;->moveTo(FF)V

    const/high16 v5, 0x40000000    # 2.0f

    mul-float/2addr v5, v10

    add-float v12, v11, v5

    :goto_1
    cmpg-float v0, v12, v8

    if-gez v0, :cond_6

    const/high16 v0, 0x40800000    # 4.0f

    mul-float v6, v5, v0

    sub-float v7, v8, v12

    div-float/2addr v7, v6

    const/high16 v0, 0x3f800000    # 1.0f

    invoke-static {v0, v7}, Ljava/lang/Math;->min(FF)F

    move-result v0

    sub-float v7, v12, v11

    div-float/2addr v7, v6

    invoke-static {v0, v7}, Ljava/lang/Math;->min(FF)F

    move-result v0

    mul-float v6, v12, v3

    sub-float/2addr v6, v4

    float-to-double v6, v6

    invoke-static {v6, v7}, Ljava/lang/Math;->sin(D)D

    move-result-wide v6

    double-to-float v6, v6

    mul-float/2addr v6, v2

    mul-float/2addr v6, v0

    add-float/2addr v6, v13

    invoke-virtual {v1, v12, v6}, Landroid/graphics/Path;->lineTo(FF)V

    add-float/2addr v12, v5

    goto :goto_1

    :cond_6
    invoke-virtual {v1, v8, v13}, Landroid/graphics/Path;->lineTo(FF)V

    invoke-virtual {p1, v1, v9}, Landroid/graphics/Canvas;->drawPath(Landroid/graphics/Path;Landroid/graphics/Paint;)V

    invoke-virtual {p0}, Landroid/view/View;->isAttachedToWindow()Z

    move-result v0

    if-eqz v0, :cond_8

    invoke-virtual {p0}, Landroid/view/View;->isShown()Z

    move-result v0

    if-eqz v0, :cond_8

    invoke-virtual {p0}, Landroid/view/View;->postInvalidateOnAnimation()V

    goto :goto_2

    :cond_7
    move-object v1, p1

    move v2, v11

    move v3, v13

    move v4, v8

    move v5, v13

    move-object v6, v9

    invoke-virtual/range {v1 .. v6}, Landroid/graphics/Canvas;->drawLine(FFFFLandroid/graphics/Paint;)V

    :cond_8
    :goto_2
    sget-object v0, Landroid/graphics/Paint$Style;->FILL:Landroid/graphics/Paint$Style;

    invoke-virtual {v9, v0}, Landroid/graphics/Paint;->setStyle(Landroid/graphics/Paint$Style;)V

    const v0, 0x44ffffff

    invoke-virtual {v9, v0}, Landroid/graphics/Paint;->setColor(I)V

    const/high16 v0, 0x41080000    # 8.5f

    mul-float/2addr v0, v10

    invoke-virtual {p1, v8, v13, v0, v9}, Landroid/graphics/Canvas;->drawCircle(FFFLandroid/graphics/Paint;)V

    const/4 v0, -0x1

    invoke-virtual {v9, v0}, Landroid/graphics/Paint;->setColor(I)V

    const/high16 v0, 0x40b00000    # 5.5f

    mul-float/2addr v0, v10

    invoke-virtual {p1, v8, v13, v0, v9}, Landroid/graphics/Canvas;->drawCircle(FFFLandroid/graphics/Paint;)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    const/4 v0, 0x1

    return v0

    :cond_9
    :goto_5
    return v3

    :catchall_0
    const/4 v0, 0x0

    :cond_a
    :goto_6
    return v0
.end method

.method public static drawVolumeBar(Lcom/android/systemui/MiPlayVolumeBar;Landroid/graphics/Canvas;)Z
    .locals 12

    const/4 v0, 0x0

    if-eqz p0, :cond_a

    if-nez p1, :cond_0

    goto/16 :goto_6

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/view/View;->getContext()Landroid/content/Context;

    move-result-object v1

    invoke-static {v1}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v1

    if-nez v1, :cond_1

    return v0

    :cond_1
    invoke-virtual {p0}, Landroid/view/View;->getWidth()I

    move-result v1

    invoke-virtual {p0}, Landroid/view/View;->getHeight()I

    move-result v2

    const/4 v3, 0x1

    if-lez v1, :cond_9

    if-gtz v2, :cond_2

    goto/16 :goto_5

    :cond_2
    int-to-float v1, v1

    int-to-float v2, v2

    const/high16 v4, 0x3f000000    # 0.5f

    mul-float v5, v2, v4

    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v6

    invoke-virtual {v6}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v6

    iget v6, v6, Landroid/util/DisplayMetrics;->density:F

    new-instance v7, Landroid/graphics/RectF;

    const/4 v8, 0x0

    invoke-direct {v7, v8, v8, v1, v2}, Landroid/graphics/RectF;-><init>(FFFF)V

    new-instance v9, Landroid/graphics/Path;

    invoke-direct {v9}, Landroid/graphics/Path;-><init>()V

    sget-object v10, Landroid/graphics/Path$Direction;->CW:Landroid/graphics/Path$Direction;

    invoke-virtual {v9, v7, v5, v5, v10}, Landroid/graphics/Path;->addRoundRect(Landroid/graphics/RectF;FFLandroid/graphics/Path$Direction;)V

    new-instance v10, Landroid/graphics/Paint;

    invoke-direct {v10, v3}, Landroid/graphics/Paint;-><init>(I)V

    sget-object v11, Landroid/graphics/Paint$Style;->FILL:Landroid/graphics/Paint$Style;

    invoke-virtual {v10, v11}, Landroid/graphics/Paint;->setStyle(Landroid/graphics/Paint$Style;)V

    const v11, 0x2effffff

    invoke-virtual {v10, v11}, Landroid/graphics/Paint;->setColor(I)V

    invoke-virtual {p1, v7, v5, v5, v10}, Landroid/graphics/Canvas;->drawRoundRect(Landroid/graphics/RectF;FFLandroid/graphics/Paint;)V

    invoke-virtual {p0}, Landroid/widget/SeekBar;->getMax()I

    move-result v11

    if-gtz v11, :cond_3

    const/16 v11, 0x3e8

    :cond_3
    invoke-virtual {p0}, Landroid/widget/SeekBar;->getProgress()I

    move-result p0

    int-to-float p0, p0

    int-to-float v11, v11

    div-float/2addr p0, v11

    cmpg-float v11, p0, v8

    if-gez v11, :cond_4

    move p0, v8

    :cond_4
    const/high16 v11, 0x3f800000    # 1.0f

    cmpl-float v11, p0, v11

    if-lez v11, :cond_5

    const/high16 p0, 0x3f800000    # 1.0f

    :cond_5
    const v11, 0x3a83126f    # 0.001f

    cmpl-float v11, p0, v11

    if-lez v11, :cond_6

    invoke-virtual {p1}, Landroid/graphics/Canvas;->save()I

    invoke-virtual {p1, v9}, Landroid/graphics/Canvas;->clipPath(Landroid/graphics/Path;)Z

    mul-float v9, v1, p0

    new-instance v11, Landroid/graphics/RectF;

    invoke-direct {v11, v8, v8, v9, v2}, Landroid/graphics/RectF;-><init>(FFFF)V

    const v8, -0x14000001

    invoke-virtual {v10, v8}, Landroid/graphics/Paint;->setColor(I)V

    invoke-virtual {p1, v11, v5, v5, v10}, Landroid/graphics/Canvas;->drawRoundRect(Landroid/graphics/RectF;FFLandroid/graphics/Paint;)V

    invoke-virtual {p1}, Landroid/graphics/Canvas;->restore()V

    :cond_6
    sget-object v8, Landroid/graphics/Paint$Style;->STROKE:Landroid/graphics/Paint$Style;

    invoke-virtual {v10, v8}, Landroid/graphics/Paint;->setStyle(Landroid/graphics/Paint$Style;)V

    const/high16 v8, 0x3f800000    # 1.0f

    mul-float/2addr v8, v6

    invoke-virtual {v10, v8}, Landroid/graphics/Paint;->setStrokeWidth(F)V

    const v9, 0x48ffffff

    invoke-virtual {v10, v9}, Landroid/graphics/Paint;->setColor(I)V

    mul-float/2addr v8, v4

    invoke-virtual {v7, v8, v8}, Landroid/graphics/RectF;->inset(FF)V

    sub-float v8, v5, v8

    invoke-virtual {p1, v7, v8, v8, v10}, Landroid/graphics/Canvas;->drawRoundRect(Landroid/graphics/RectF;FFLandroid/graphics/Paint;)V

    const/high16 v7, 0x42c80000    # 100.0f

    mul-float/2addr v7, p0

    invoke-static {v7}, Ljava/lang/Math;->round(F)I

    move-result v7

    new-instance v8, Ljava/lang/StringBuilder;

    invoke-direct {v8}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v8, v7}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v7, "%"

    invoke-virtual {v8, v7}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v8}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v7

    sget-object v8, Landroid/graphics/Paint$Style;->FILL:Landroid/graphics/Paint$Style;

    invoke-virtual {v10, v8}, Landroid/graphics/Paint;->setStyle(Landroid/graphics/Paint$Style;)V

    const/high16 v8, 0x41400000    # 12.0f

    mul-float/2addr v8, v6

    invoke-virtual {v10, v8}, Landroid/graphics/Paint;->setTextSize(F)V

    sget-object v8, Landroid/graphics/Typeface;->DEFAULT_BOLD:Landroid/graphics/Typeface;

    invoke-virtual {v10, v8}, Landroid/graphics/Paint;->setTypeface(Landroid/graphics/Typeface;)Landroid/graphics/Typeface;

    sget-object v8, Landroid/graphics/Paint$Align;->RIGHT:Landroid/graphics/Paint$Align;

    invoke-virtual {v10, v8}, Landroid/graphics/Paint;->setTextAlign(Landroid/graphics/Paint$Align;)V

    const v8, 0x3f570a3d    # 0.84f

    cmpl-float p0, p0, v8

    if-ltz p0, :cond_7

    const p0, -0x33e5e5e6

    goto :goto_0

    :cond_7
    const p0, -0x14000001

    :goto_0
    invoke-virtual {v10, p0}, Landroid/graphics/Paint;->setColor(I)V

    invoke-virtual {v10}, Landroid/graphics/Paint;->getFontMetrics()Landroid/graphics/Paint$FontMetrics;

    move-result-object p0

    iget v8, p0, Landroid/graphics/Paint$FontMetrics;->ascent:F

    iget p0, p0, Landroid/graphics/Paint$FontMetrics;->descent:F

    add-float/2addr v8, p0

    mul-float/2addr v8, v4

    sub-float/2addr v5, v8

    const/high16 p0, 0x41400000    # 12.0f

    mul-float/2addr p0, v6

    sub-float/2addr v1, p0

    invoke-virtual {p1, v7, v1, v5, v10}, Landroid/graphics/Canvas;->drawText(Ljava/lang/String;FFLandroid/graphics/Paint;)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    return v3

    :cond_9
    :goto_5
    return v3

    :catchall_0
    :cond_a
    :goto_6
    return v0
.end method

.method public static getSelectedDeviceBlendToken(Landroid/content/Context;Lmiuix/theme/token/ColorBlendToken;)Lmiuix/theme/token/ColorBlendToken;
    .locals 5

    :try_start_0
    invoke-static {p0}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v0

    if-nez v0, :cond_0

    return-object p1

    :cond_0
    sget-object v0, Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->sSelectedDeviceToken:Lmiuix/theme/token/ColorBlendToken;

    if-nez v0, :cond_1

    new-instance v0, Lmiuix/theme/token/ColorBlendToken$Builder;

    invoke-direct {v0}, Lmiuix/theme/token/ColorBlendToken$Builder;-><init>()V

    const v1, 0x58b8b8b8

    const v2, -0xd75c00

    const v3, 0x36ffffff

    filled-new-array {v1, v2, v3}, [I

    move-result-object v1

    sget-object v2, Lmiuix/theme/token/BlendModeToken;->LINEAR_LIGHT:Lmiuix/theme/token/BlendModeToken;

    iget v2, v2, Lmiuix/theme/token/BlendModeToken;->value:I

    sget-object v3, Lmiuix/theme/token/BlendModeToken;->LAB:Lmiuix/theme/token/BlendModeToken;

    iget v3, v3, Lmiuix/theme/token/BlendModeToken;->value:I

    sget-object v4, Lmiuix/theme/token/BlendModeToken;->SRC_OVER:Lmiuix/theme/token/BlendModeToken;

    iget v4, v4, Lmiuix/theme/token/BlendModeToken;->value:I

    filled-new-array {v2, v3, v4}, [I

    move-result-object v2

    invoke-virtual {v0, v1, v2}, Lmiuix/theme/token/ColorBlendToken$Builder;->setConfig([I[I)Lmiuix/theme/token/ColorBlendToken$Builder;

    move-result-object v0

    invoke-virtual {v0}, Lmiuix/theme/token/ColorBlendToken$Builder;->build()Lmiuix/theme/token/ColorBlendToken;

    move-result-object v0

    sput-object v0, Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->sSelectedDeviceToken:Lmiuix/theme/token/ColorBlendToken;
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    :cond_1
    if-eqz v0, :cond_2

    return-object v0

    :catchall_0
    :cond_2
    return-object p1
.end method

.method public static styleDeviceItem(Landroid/view/View;Z)V
    .locals 4

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/view/View;->getContext()Landroid/content/Context;

    move-result-object v0

    invoke-static {v0}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v1

    if-nez v1, :cond_1

    return-void

    :cond_1
    invoke-virtual {v0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    invoke-virtual {v1}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v1

    iget v1, v1, Landroid/util/DisplayMetrics;->density:F

    const/high16 v2, 0x41a00000    # 20.0f

    mul-float/2addr v1, v2

    invoke-static {p0, v1}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->applyGlass(Landroid/view/View;F)V

    invoke-static {v0}, Lmiui/systemui/util/MiBlurCompat;->getBackgroundBlurOpenedInDefaultTheme(Landroid/content/Context;)Z

    move-result v0

    if-nez v0, :cond_3

    new-instance v0, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v0}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    if-eqz p1, :cond_2

    const v2, 0x38ffffff

    goto :goto_0

    :cond_2
    const v2, 0x1affffff

    :goto_0
    invoke-virtual {v0, v2}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    invoke-virtual {v0, v1}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    invoke-virtual {p0, v0}, Landroid/view/View;->setBackground(Landroid/graphics/drawable/Drawable;)V

    :cond_3
    sget v0, Lcom/android/systemui/miplay/R$id;->device_title:I

    invoke-virtual {p0, v0}, Landroid/view/View;->findViewById(I)Landroid/view/View;

    move-result-object v0

    instance-of v1, v0, Landroid/widget/TextView;

    if-eqz v1, :cond_5

    check-cast v0, Landroid/widget/TextView;

    if-eqz p1, :cond_4

    const/4 v1, -0x1

    goto :goto_1

    :cond_4
    const v1, -0x33000001    # -1.3421772E8f

    :goto_1
    invoke-virtual {v0, v1}, Landroid/widget/TextView;->setTextColor(I)V

    :cond_5
    sget v0, Lcom/android/systemui/miplay/R$id;->device_icon:I

    invoke-virtual {p0, v0}, Landroid/view/View;->findViewById(I)Landroid/view/View;

    move-result-object v0

    instance-of v1, v0, Landroid/widget/ImageView;

    if-eqz v1, :cond_7

    check-cast v0, Landroid/widget/ImageView;

    if-eqz p1, :cond_6

    const v1, -0xa35701

    goto :goto_2

    :cond_6
    const v1, -0x33000001    # -1.3421772E8f

    :goto_2
    invoke-static {v1}, Landroid/content/res/ColorStateList;->valueOf(I)Landroid/content/res/ColorStateList;

    move-result-object v1

    invoke-static {v0, v1}, Landroidx/core/widget/ImageViewCompat;->setImageTintList(Landroid/widget/ImageView;Landroid/content/res/ColorStateList;)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    :catchall_0
    :cond_7
    return-void
.end method

.method public static styleHeader(Lcom/android/systemui/QSControlMiPlayDetailHeader;)V
    .locals 5

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/widget/LinearLayout;->getContext()Landroid/content/Context;

    move-result-object v4

    invoke-static {v4}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v1

    if-nez v1, :cond_1

    return-void

    :cond_1
    invoke-virtual {v4}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    iget v0, v0, Landroid/util/DisplayMetrics;->density:F

    const/high16 v1, 0x40a00000    # 5.0f

    mul-float/2addr v1, v0

    float-to-int v1, v1

    sget v2, Lcom/android/systemui/miplay/R$id;->play:I

    invoke-virtual {p0, v2}, Landroid/widget/LinearLayout;->findViewById(I)Landroid/view/View;

    move-result-object v2

    if-eqz v2, :cond_2

    invoke-static {v0}, Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->createPlayPillDrawable(F)Landroid/graphics/drawable/GradientDrawable;

    move-result-object v3

    invoke-virtual {v2, v3}, Landroid/view/View;->setBackground(Landroid/graphics/drawable/Drawable;)V

    invoke-virtual {v2, v1, v1, v1, v1}, Landroid/view/View;->setPadding(IIII)V

    :cond_2
    sget v2, Lcom/android/systemui/miplay/R$id;->video_play:I

    invoke-virtual {p0, v2}, Landroid/widget/LinearLayout;->findViewById(I)Landroid/view/View;

    move-result-object v2

    if-eqz v2, :cond_3

    invoke-static {v0}, Lmiui/systemui/controlcenter/panel/main/media/MediaDetailUiHelper;->createPlayPillDrawable(F)Landroid/graphics/drawable/GradientDrawable;

    move-result-object v3

    invoke-virtual {v2, v3}, Landroid/view/View;->setBackground(Landroid/graphics/drawable/Drawable;)V

    invoke-virtual {v2, v1, v1, v1, v1}, Landroid/view/View;->setPadding(IIII)V

    :cond_3
    sget v1, Lcom/android/systemui/miplay/R$id;->cover:I

    invoke-virtual {p0, v1}, Landroid/widget/LinearLayout;->findViewById(I)Landroid/view/View;

    move-result-object v1

    if-eqz v1, :cond_4

    const/high16 v2, 0x41a00000    # 20.0f

    mul-float/2addr v2, v0

    invoke-static {v1, v2}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->applyGlass(Landroid/view/View;F)V

    :cond_4
    invoke-virtual {v4}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    const-string v2, "coverParent"

    const-string v3, "id"

    invoke-virtual {v4}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object v4

    invoke-virtual {v1, v2, v3, v4}, Landroid/content/res/Resources;->getIdentifier(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I

    move-result v1

    if-eqz v1, :cond_5

    invoke-virtual {p0, v1}, Landroid/widget/LinearLayout;->findViewById(I)Landroid/view/View;

    move-result-object v1

    if-eqz v1, :cond_5

    const/high16 v2, 0x40c00000    # 6.0f

    mul-float/2addr v2, v0

    invoke-virtual {v1, v2}, Landroid/view/View;->setElevation(F)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    :catchall_0
    :cond_5
    return-void
.end method

.method public static updateHeaderCoverRadius(Lcom/android/systemui/QSControlMiPlayDetailHeader;F)V
    .locals 1

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    sget v0, Lcom/android/systemui/miplay/R$id;->cover:I

    invoke-virtual {p0, v0}, Landroid/widget/LinearLayout;->findViewById(I)Landroid/view/View;

    move-result-object p0

    if-eqz p0, :cond_1

    invoke-static {p0, p1}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->applyGlass(Landroid/view/View;F)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    :catchall_0
    :cond_1
    return-void
.end method
