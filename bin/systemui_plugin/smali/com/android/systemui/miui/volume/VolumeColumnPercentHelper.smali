.class public Lcom/android/systemui/miui/volume/VolumeColumnPercentHelper;
.super Ljava/lang/Object;
.source "VolumeColumnPercentHelper.java"


# static fields
.field private static sPaint:Landroid/graphics/Paint;


# direct methods
.method public constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method private static getPaint(Landroid/content/Context;)Landroid/graphics/Paint;
    .locals 3

    sget-object v0, Lcom/android/systemui/miui/volume/VolumeColumnPercentHelper;->sPaint:Landroid/graphics/Paint;

    if-nez v0, :cond_0

    new-instance v0, Landroid/graphics/Paint;

    const/4 v1, 0x1

    invoke-direct {v0, v1}, Landroid/graphics/Paint;-><init>(I)V

    sget-object v1, Landroid/graphics/Paint$Align;->CENTER:Landroid/graphics/Paint$Align;

    invoke-virtual {v0, v1}, Landroid/graphics/Paint;->setTextAlign(Landroid/graphics/Paint$Align;)V

    const-string v1, "sans-serif-medium"

    const/4 v2, 0x0

    invoke-static {v1, v2}, Landroid/graphics/Typeface;->create(Ljava/lang/String;I)Landroid/graphics/Typeface;

    move-result-object v1

    invoke-virtual {v0, v1}, Landroid/graphics/Paint;->setTypeface(Landroid/graphics/Typeface;)Landroid/graphics/Typeface;

    sput-object v0, Lcom/android/systemui/miui/volume/VolumeColumnPercentHelper;->sPaint:Landroid/graphics/Paint;

    :cond_0
    if-eqz p0, :cond_1

    invoke-virtual {p0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    invoke-virtual {v1}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v1

    iget v1, v1, Landroid/util/DisplayMetrics;->density:F

    const/high16 v2, 0x41400000    # 12.0f

    mul-float/2addr v1, v2

    invoke-virtual {v0, v1}, Landroid/graphics/Paint;->setTextSize(F)V

    :cond_1
    return-object v0
.end method

.method public static invalidateFromProgressView(Landroid/view/View;)V
    .locals 1

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object p0

    instance-of v0, p0, Landroid/view/View;

    if-eqz v0, :cond_1

    check-cast p0, Landroid/view/View;

    invoke-virtual {p0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object p0

    instance-of v0, p0, Landroid/view/View;

    if-eqz v0, :cond_1

    check-cast p0, Landroid/view/View;

    invoke-virtual {p0}, Landroid/view/View;->invalidate()V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    :cond_1
    return-void
.end method

.method private static isEnabled(Landroid/content/Context;)Z
    .locals 3

    const/4 v0, 0x1

    if-nez p0, :cond_0

    return v0

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v1

    if-nez v1, :cond_1

    return v0

    :cond_1
    const-string v2, "hyperur_cc_slider_percent"

    invoke-static {v1, v2, v0}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v1
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    if-eqz v1, :cond_2

    return v0

    :cond_2
    const/4 v0, 0x0

    return v0

    :catch_0
    return v0
.end method

.method public static drawPercent(Landroid/view/ViewGroup;Landroid/graphics/Canvas;)V
    .locals 9

    if-eqz p0, :cond_b

    if-nez p1, :cond_0

    goto/16 :goto_2

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object v0

    invoke-static {v0}, Lcom/android/systemui/miui/volume/VolumeColumnPercentHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v1

    if-nez v1, :cond_1

    return-void

    :cond_1
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v1

    const/4 v2, 0x0

    const/4 v3, 0x0

    const/4 v4, 0x0

    :goto_0
    if-ge v4, v1, :cond_4

    invoke-virtual {p0, v4}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v5

    instance-of v6, v5, Lcom/android/systemui/miui/volume/MiuiVolumeSeekBar;

    if-eqz v6, :cond_2

    move-object v2, v5

    check-cast v2, Lcom/android/systemui/miui/volume/MiuiVolumeSeekBar;

    goto :goto_1

    :cond_2
    instance-of v6, v5, Landroid/widget/TextView;

    if-eqz v6, :cond_3

    invoke-virtual {v5}, Landroid/view/View;->getVisibility()I

    move-result v6

    if-nez v6, :cond_3

    const/4 v3, 0x1

    :cond_3
    :goto_1
    add-int/lit8 v4, v4, 0x1

    goto :goto_0

    :cond_4
    if-eqz v2, :cond_b

    if-eqz v3, :cond_5

    return-void

    :cond_5
    invoke-virtual {v2}, Landroid/widget/SeekBar;->getWidth()I

    move-result v1

    invoke-virtual {v2}, Landroid/widget/SeekBar;->getHeight()I

    move-result v3

    if-lez v1, :cond_b

    if-gtz v3, :cond_6

    return-void

    :cond_6
    invoke-virtual {v2}, Landroid/widget/SeekBar;->getMax()I

    move-result v4

    invoke-virtual {v2}, Landroid/widget/SeekBar;->getMin()I

    move-result v5

    sub-int v6, v4, v5

    if-gtz v6, :cond_7

    return-void

    :cond_7
    invoke-virtual {v2}, Landroid/widget/SeekBar;->getProgress()I

    move-result v7

    sub-int/2addr v7, v5

    mul-int/lit8 v7, v7, 0x64

    div-int/lit8 v8, v6, 0x2

    add-int/2addr v7, v8

    div-int/2addr v7, v6

    if-gez v7, :cond_8

    const/4 v7, 0x0

    :cond_8
    const/16 v5, 0x64

    if-le v7, v5, :cond_9

    move v7, v5

    :cond_9
    invoke-static {v0}, Lcom/android/systemui/miui/volume/VolumeColumnPercentHelper;->getPaint(Landroid/content/Context;)Landroid/graphics/Paint;

    move-result-object v0

    const/16 v5, 0x48

    if-lt v7, v5, :cond_a

    const v5, -0x33e5e5e6

    goto :goto_3

    :cond_a
    const v5, -0x19000001

    :goto_3
    invoke-virtual {v0, v5}, Landroid/graphics/Paint;->setColor(I)V

    new-instance v5, Ljava/lang/StringBuilder;

    invoke-direct {v5}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v5, v7}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v6, "%"

    invoke-virtual {v5, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v5}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v5

    invoke-virtual {v2}, Landroid/widget/SeekBar;->getLeft()I

    move-result v6

    int-to-float v6, v6

    int-to-float v1, v1

    const/high16 v7, 0x3f000000    # 0.5f

    mul-float/2addr v1, v7

    add-float/2addr v6, v1

    invoke-virtual {v2}, Landroid/widget/SeekBar;->getTop()I

    move-result v1

    int-to-float v1, v1

    int-to-float v2, v3

    const v3, 0x3e99999a    # 0.3f

    mul-float/2addr v2, v3

    add-float/2addr v1, v2

    invoke-virtual {p1, v5, v6, v1, v0}, Landroid/graphics/Canvas;->drawText(Ljava/lang/String;FFLandroid/graphics/Paint;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    :cond_b
    :goto_2
    return-void
.end method
