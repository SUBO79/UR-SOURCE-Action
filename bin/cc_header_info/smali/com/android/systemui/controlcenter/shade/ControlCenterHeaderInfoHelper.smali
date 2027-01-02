.class public final Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;
.super Ljava/lang/Object;
.source "ControlCenterHeaderInfoHelper.java"


# annotations
.annotation system Ldalvik/annotation/MemberClasses;
    value = {
        Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper$RefreshRunnable;
    }
.end annotation


# static fields
.field private static final DEFAULT_SIGNATURE:Ljava/lang/String; = "HyperUR"

.field private static final KEY_ENABLED:Ljava/lang/String; = "hyperur_cc_header_info_enabled"

.field private static final KEY_SIGNATURE:Ljava/lang/String; = "hyperur_cc_header_signature"

.field private static final LOG_TAG:Ljava/lang/String; = "HyperURHeader"

.field private static final REFRESH_INTERVAL_MS:J = 0x7d0L

.field private static final TAG_CONTAINER:Ljava/lang/String; = "ur_cc_header_info"

.field private static sDateViewId:I

.field private static sHandler:Landroid/os/Handler;


# direct methods
.method public constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method private static getHandler()Landroid/os/Handler;
    .locals 2

    sget-object v0, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->sHandler:Landroid/os/Handler;

    if-nez v0, :cond_0

    new-instance v0, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v1

    invoke-direct {v0, v1}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    sput-object v0, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->sHandler:Landroid/os/Handler;

    :cond_0
    return-object v0
.end method

.method private static getDateViewId(Landroid/content/Context;)I
    .locals 4

    sget v0, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->sDateViewId:I

    if-eqz v0, :cond_0

    return v0

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    const-string v2, "normal_control_center_date_view"

    const-string v3, "id"

    invoke-virtual {p0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object p0

    invoke-virtual {v1, v2, v3, p0}, Landroid/content/res/Resources;->getIdentifier(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I

    move-result v0

    if-eqz v0, :cond_1

    sput v0, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->sDateViewId:I
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    :cond_1
    return v0
.end method

.method private static dp(Landroid/content/Context;F)I
    .locals 1

    invoke-virtual {p0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    iget v0, v0, Landroid/util/DisplayMetrics;->density:F

    mul-float/2addr p1, v0

    const/high16 v0, 0x3f000000    # 0.5f

    add-float/2addr p1, v0

    float-to-int v0, p1

    return v0
.end method

.method private static isEnabled(Landroid/content/Context;)Z
    .locals 3

    const/4 v0, 0x1

    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v1

    const-string v2, "hyperur_cc_header_info_enabled"

    invoke-static {v1, v2, v0}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v1
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    if-eqz v1, :cond_0

    return v0

    :cond_0
    const/4 v0, 0x0

    return v0

    :catch_0
    return v0
.end method

.method private static isPortraitHeader(Landroid/content/Context;)Z
    .locals 2

    const/4 v0, 0x0

    :try_start_0
    invoke-static {p0}, Lcom/miui/utils/configs/MiuiConfigs;->isFlipTinyScreen(Landroid/content/Context;)Z

    move-result v1

    if-eqz v1, :cond_0

    return v0

    :cond_0
    invoke-static {p0}, Lcom/miui/utils/configs/MiuiConfigs;->isVerticalMode(Landroid/content/Context;)Z

    move-result v0
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    return v0

    :catch_0
    return v0
.end method

.method private static findContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;
    .locals 1

    const-string v0, "ur_cc_header_info"

    invoke-virtual {p0, v0}, Landroid/view/ViewGroup;->findViewWithTag(Ljava/lang/Object;)Landroid/view/View;

    move-result-object p0

    instance-of v0, p0, Landroid/widget/LinearLayout;

    if-eqz v0, :cond_0

    check-cast p0, Landroid/widget/LinearLayout;

    return-object p0

    :cond_0
    const/4 p0, 0x0

    return-object p0
.end method

.method private static ensureContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;
    .locals 10

    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->findContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;

    move-result-object v0

    if-eqz v0, :cond_0

    return-object v0

    :cond_0
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object v1

    const/high16 v2, 0x43520000    # 210.0f

    invoke-static {v1, v2}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->dp(Landroid/content/Context;F)I

    move-result v9

    new-instance v0, Landroid/widget/LinearLayout;

    invoke-direct {v0, v1}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    invoke-static {}, Landroid/view/View;->generateViewId()I

    move-result v2

    invoke-virtual {v0, v2}, Landroid/widget/LinearLayout;->setId(I)V

    const-string v2, "ur_cc_header_info"

    invoke-virtual {v0, v2}, Landroid/widget/LinearLayout;->setTag(Ljava/lang/Object;)V

    const/4 v2, 0x1

    invoke-virtual {v0, v2}, Landroid/widget/LinearLayout;->setOrientation(I)V

    const v3, 0x800013

    invoke-virtual {v0, v3}, Landroid/widget/LinearLayout;->setGravity(I)V

    const/4 v3, 0x0

    invoke-virtual {v0, v3}, Landroid/widget/LinearLayout;->setClickable(Z)V

    invoke-virtual {v0, v3}, Landroid/widget/LinearLayout;->setFocusable(Z)V

    const/4 v4, 0x0

    invoke-virtual {v0, v4}, Landroid/widget/LinearLayout;->setAlpha(F)V

    # Child 0: Signature TextView
    new-instance v4, Landroid/widget/TextView;

    invoke-direct {v4, v1}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    const/4 v5, 0x2

    const/high16 v6, 0x41500000    # 13.0f

    invoke-virtual {v4, v5, v6}, Landroid/widget/TextView;->setTextSize(IF)V

    const v6, -0x5000001    # 0xFAFFFFFF

    invoke-virtual {v4, v6}, Landroid/widget/TextView;->setTextColor(I)V

    sget-object v6, Landroid/graphics/Typeface;->DEFAULT_BOLD:Landroid/graphics/Typeface;

    invoke-virtual {v4, v6}, Landroid/widget/TextView;->setTypeface(Landroid/graphics/Typeface;)V

    invoke-virtual {v4, v2}, Landroid/widget/TextView;->setSingleLine(Z)V

    sget-object v6, Landroid/text/TextUtils$TruncateAt;->END:Landroid/text/TextUtils$TruncateAt;

    invoke-virtual {v4, v6}, Landroid/widget/TextView;->setEllipsize(Landroid/text/TextUtils$TruncateAt;)V

    invoke-virtual {v4, v3}, Landroid/widget/TextView;->setIncludeFontPadding(Z)V

    invoke-virtual {v4, v9}, Landroid/widget/TextView;->setMaxWidth(I)V

    const v6, 0x3cf5c28f    # 0.03f

    invoke-virtual {v4, v6}, Landroid/widget/TextView;->setLetterSpacing(F)V

    const/high16 v6, 0x40000000    # 2.0f

    const/4 v7, 0x0

    const/high16 v8, 0x3f800000    # 1.0f

    const/high16 v2, 0x55000000

    invoke-virtual {v4, v6, v7, v8, v2}, Landroid/widget/TextView;->setShadowLayer(FFFI)V

    const-string v6, "HyperUR"

    invoke-virtual {v4, v6}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    new-instance v6, Landroid/widget/LinearLayout$LayoutParams;

    const/4 v7, -0x2

    invoke-direct {v6, v7, v7}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v0, v4, v6}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    # Child 1: Telemetry Stats TextView
    new-instance v4, Landroid/widget/TextView;

    invoke-direct {v4, v1}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    const/high16 v6, 0x41380000    # 11.5f

    invoke-virtual {v4, v5, v6}, Landroid/widget/TextView;->setTextSize(IF)V

    const v6, -0x1f000001    # 0xE0FFFFFF

    invoke-virtual {v4, v6}, Landroid/widget/TextView;->setTextColor(I)V

    const/4 v5, 0x1

    invoke-virtual {v4, v5}, Landroid/widget/TextView;->setSingleLine(Z)V

    sget-object v5, Landroid/text/TextUtils$TruncateAt;->END:Landroid/text/TextUtils$TruncateAt;

    invoke-virtual {v4, v5}, Landroid/widget/TextView;->setEllipsize(Landroid/text/TextUtils$TruncateAt;)V

    invoke-virtual {v4, v3}, Landroid/widget/TextView;->setIncludeFontPadding(Z)V

    invoke-virtual {v4, v9}, Landroid/widget/TextView;->setMaxWidth(I)V

    const/high16 v5, 0x40000000    # 2.0f

    const/4 v6, 0x0

    invoke-virtual {v4, v5, v6, v8, v2}, Landroid/widget/TextView;->setShadowLayer(FFFI)V

    const-string v5, "--\u00b0C \u00b7 0W \u00b7 --GB"

    invoke-virtual {v4, v5}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    new-instance v5, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v5, v7, v7}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    const/high16 v6, 0x40000000    # 2.0f

    invoke-static {v1, v6}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->dp(Landroid/content/Context;F)I

    move-result v1

    iput v1, v5, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    invoke-virtual {v0, v4, v5}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    new-instance v1, Landroidx/constraintlayout/widget/ConstraintLayout$LayoutParams;

    invoke-direct {v1, v7, v7}, Landroidx/constraintlayout/widget/ConstraintLayout$LayoutParams;-><init>(II)V

    invoke-virtual {p0, v0, v1}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    return-object v0
.end method

.method private static getFolme(Landroid/widget/LinearLayout;)Lmiuix/animation/IFolme;
    .locals 3

    invoke-virtual {p0}, Landroid/widget/LinearLayout;->getChildCount()I

    move-result v0

    const/4 v1, 0x2

    if-lt v0, v1, :cond_1

    const/4 v0, 0x1

    invoke-virtual {p0, v0}, Landroid/widget/LinearLayout;->getChildAt(I)Landroid/view/View;

    move-result-object v1

    invoke-virtual {v1}, Landroid/view/View;->getTag()Ljava/lang/Object;

    move-result-object v2

    instance-of v0, v2, Lmiuix/animation/IFolme;

    if-eqz v0, :cond_0

    check-cast v2, Lmiuix/animation/IFolme;

    return-object v2

    :cond_0
    const/4 v0, 0x1

    new-array v0, v0, [Landroid/view/View;

    const/4 v2, 0x0

    aput-object p0, v0, v2

    invoke-static {v0}, Lmiuix/animation/Folme;->useAt([Landroid/view/View;)Lmiuix/animation/IFolme;

    move-result-object v0

    invoke-virtual {v1, v0}, Landroid/view/View;->setTag(Ljava/lang/Object;)V

    return-object v0

    :cond_1
    const/4 v0, 0x1

    new-array v0, v0, [Landroid/view/View;

    const/4 v1, 0x0

    aput-object p0, v0, v1

    invoke-static {v0}, Lmiuix/animation/Folme;->useAt([Landroid/view/View;)Lmiuix/animation/IFolme;

    move-result-object v0

    return-object v0
.end method

.method private static startTicker(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V
    .locals 4

    invoke-virtual {p1}, Landroid/widget/LinearLayout;->getChildCount()I

    move-result v0

    if-gtz v0, :cond_0

    return-void

    :cond_0
    const/4 v0, 0x0

    invoke-virtual {p1, v0}, Landroid/widget/LinearLayout;->getChildAt(I)Landroid/view/View;

    move-result-object v0

    invoke-virtual {v0}, Landroid/view/View;->getTag()Ljava/lang/Object;

    move-result-object v1

    instance-of v2, v1, Ljava/lang/Runnable;

    if-eqz v2, :cond_1

    check-cast v1, Ljava/lang/Runnable;

    goto :goto_0

    :cond_1
    new-instance v1, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper$RefreshRunnable;

    invoke-direct {v1, p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper$RefreshRunnable;-><init>(Landroid/view/ViewGroup;)V

    invoke-virtual {v0, v1}, Landroid/view/View;->setTag(Ljava/lang/Object;)V

    :goto_0
    invoke-static {}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->getHandler()Landroid/os/Handler;

    move-result-object v0

    invoke-virtual {v0, v1}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    const-wide/16 v2, 0x7d0

    invoke-virtual {v0, v1, v2, v3}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    return-void
.end method

.method private static stopTicker(Landroid/widget/LinearLayout;)V
    .locals 2

    if-eqz p0, :cond_0

    invoke-virtual {p0}, Landroid/widget/LinearLayout;->getChildCount()I

    move-result v0

    if-lez v0, :cond_0

    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Landroid/widget/LinearLayout;->getChildAt(I)Landroid/view/View;

    move-result-object v0

    invoke-virtual {v0}, Landroid/view/View;->getTag()Ljava/lang/Object;

    move-result-object v0

    instance-of v1, v0, Ljava/lang/Runnable;

    if-eqz v1, :cond_0

    invoke-static {}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->getHandler()Landroid/os/Handler;

    move-result-object v1

    check-cast v0, Ljava/lang/Runnable;

    invoke-virtual {v1, v0}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    :cond_0
    return-void
.end method

.method public static configureConstraintSet(Landroidx/constraintlayout/widget/ConstraintLayout;Landroidx/constraintlayout/widget/ConstraintSet;)V
    .locals 6

    :try_start_0
    if-eqz p0, :cond_3

    if-nez p1, :cond_0

    goto :goto_1

    :cond_0
    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->ensureContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;

    move-result-object v0

    invoke-virtual {v0}, Landroid/widget/LinearLayout;->getId()I

    move-result v1

    invoke-virtual {p0}, Landroidx/constraintlayout/widget/ConstraintLayout;->getContext()Landroid/content/Context;

    move-result-object v2

    invoke-static {v2}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->getDateViewId(Landroid/content/Context;)I

    move-result v4

    const/4 v3, -0x2

    invoke-virtual {p1, v1, v3}, Landroidx/constraintlayout/widget/ConstraintSet;->constrainWidth(II)V

    invoke-virtual {p1, v1, v3}, Landroidx/constraintlayout/widget/ConstraintSet;->constrainHeight(II)V

    const/4 v3, 0x6

    const/4 v5, 0x0

    invoke-virtual {p1, v1, v3, v5, v3}, Landroidx/constraintlayout/widget/ConstraintSet;->connect(IIII)V

    if-eqz v4, :cond_1

    const/4 v3, 0x4

    const/4 v5, 0x3

    invoke-virtual {p1, v1, v3, v4, v5}, Landroidx/constraintlayout/widget/ConstraintSet;->connect(IIII)V

    const/high16 v5, 0x41000000    # 8.0f

    invoke-static {v2, v5}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->dp(Landroid/content/Context;F)I

    move-result v5

    invoke-virtual {p1, v1, v3, v5}, Landroidx/constraintlayout/widget/ConstraintSet;->setMargin(III)V

    :cond_1
    invoke-static {v2}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isPortraitHeader(Landroid/content/Context;)Z

    move-result v3

    if-eqz v3, :cond_2

    invoke-static {v2}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v2

    if-eqz v2, :cond_2

    const/4 v2, 0x0

    invoke-virtual {p1, v1, v2}, Landroidx/constraintlayout/widget/ConstraintSet;->setVisibility(II)V

    if-eqz v4, :cond_1a

    invoke-virtual {p0, v4}, Landroidx/constraintlayout/widget/ConstraintLayout;->findViewById(I)Landroid/view/View;

    move-result-object v1

    if-eqz v1, :cond_1a

    invoke-virtual {v1}, Landroid/view/View;->getAlpha()F

    move-result v1

    invoke-virtual {v0, v1}, Landroid/widget/LinearLayout;->setAlpha(F)V

    :cond_1a
    invoke-static {p0, v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->refresh(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V

    goto :goto_1

    :cond_2
    const/16 v2, 0x8

    invoke-virtual {p1, v1, v2}, Landroidx/constraintlayout/widget/ConstraintSet;->setVisibility(II)V

    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->stopTicker(Landroid/widget/LinearLayout;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    goto :goto_1

    :catch_0
    move-exception v0

    const-string v1, "HyperURHeader"

    const-string v2, "configureConstraintSet failed"

    invoke-static {v1, v2, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_3
    :goto_1
    return-void
.end method

.method public static syncAlphaFromChild(Landroid/view/View;F)V
    .locals 2

    :try_start_0
    if-nez p0, :cond_0

    return-void

    :cond_0
    invoke-virtual {p0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object p0

    instance-of v0, p0, Landroid/view/ViewGroup;

    if-nez v0, :cond_1

    return-void

    :cond_1
    check-cast p0, Landroid/view/ViewGroup;

    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->findContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;

    move-result-object v0

    if-nez v0, :cond_2

    return-void

    :cond_2
    invoke-virtual {v0, p1}, Landroid/widget/LinearLayout;->setAlpha(F)V

    const v1, 0x3d4ccccd    # 0.05f

    cmpl-float v1, p1, v1

    if-gtz v1, :cond_3

    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->stopTicker(Landroid/widget/LinearLayout;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    :cond_3
    return-void
.end method

.method public static syncTranslationYFromChild(Landroid/view/View;F)V
    .locals 1

    :try_start_0
    if-nez p0, :cond_0

    return-void

    :cond_0
    invoke-virtual {p0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object p0

    instance-of v0, p0, Landroid/view/ViewGroup;

    if-eqz v0, :cond_1

    check-cast p0, Landroid/view/ViewGroup;

    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->findContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;

    move-result-object p0

    if-eqz p0, :cond_1

    invoke-virtual {p0, p1}, Landroid/widget/LinearLayout;->setTranslationY(F)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    :cond_1
    return-void
.end method

.method public static onAppearanceChangedForController(Lcom/android/systemui/controlcenter/shade/CombinedHeaderController;ZZ)V
    .locals 0

    if-eqz p0, :cond_0

    iget-object p0, p0, Lcom/android/systemui/controlcenter/shade/CombinedHeaderController;->controlCenterHeaderView:Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderView;

    invoke-static {p0, p1, p2}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->onAppearanceChanged(Landroid/view/View;ZZ)V

    :cond_0
    return-void
.end method

.method public static onAppearanceChanged(Landroid/view/View;ZZ)V
    .locals 4

    :try_start_0
    instance-of v0, p0, Landroid/view/ViewGroup;

    if-nez v0, :cond_0

    return-void

    :cond_0
    check-cast p0, Landroid/view/ViewGroup;

    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->findContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;

    move-result-object v0

    if-nez v0, :cond_1

    return-void

    :cond_1
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object v1

    invoke-static {v1}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v2

    if-eqz v2, :cond_3

    invoke-static {v1}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isPortraitHeader(Landroid/content/Context;)Z

    move-result v1

    if-eqz v1, :cond_3

    const/4 v1, 0x0

    invoke-virtual {v0, v1}, Landroid/widget/LinearLayout;->setVisibility(I)V

    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->getFolme(Landroid/widget/LinearLayout;)Lmiuix/animation/IFolme;

    move-result-object v1

    if-eqz p1, :cond_2

    const/high16 v2, 0x3f800000    # 1.0f

    invoke-static {v0, v1, v2, p2}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderExpandController;->startFolmeAnimationAlpha(Landroid/view/View;Lmiuix/animation/IFolme;FZ)V

    invoke-static {p0, v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->refresh(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V

    invoke-static {p0, v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->startTicker(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V

    return-void

    :cond_2
    const/4 v2, 0x0

    invoke-static {v0, v1, v2, p2}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderExpandController;->startFolmeAnimationAlpha(Landroid/view/View;Lmiuix/animation/IFolme;FZ)V

    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->stopTicker(Landroid/widget/LinearLayout;)V

    return-void

    :cond_3
    const/16 v1, 0x8

    invoke-virtual {v0, v1}, Landroid/widget/LinearLayout;->setVisibility(I)V

    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->stopTicker(Landroid/widget/LinearLayout;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    goto :goto_0

    :catch_0
    move-exception v0

    const-string v1, "HyperURHeader"

    const-string v2, "onAppearanceChanged failed"

    invoke-static {v1, v2, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :goto_0
    return-void
.end method

.method public static onHeaderAlpha(Landroid/view/View;F)V
    .locals 3

    :try_start_0
    instance-of v0, p0, Landroid/view/ViewGroup;

    if-nez v0, :cond_0

    return-void

    :cond_0
    check-cast p0, Landroid/view/ViewGroup;

    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->findContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;

    move-result-object v0

    if-nez v0, :cond_1

    return-void

    :cond_1
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object v1

    invoke-static {v1}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v2

    if-eqz v2, :cond_3

    invoke-static {v1}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isPortraitHeader(Landroid/content/Context;)Z

    move-result v1

    if-eqz v1, :cond_3

    const/4 v1, 0x0

    invoke-virtual {v0, v1}, Landroid/widget/LinearLayout;->setVisibility(I)V

    const v1, 0x3d4ccccd    # 0.05f

    cmpl-float v2, p1, v1

    if-lez v2, :cond_2

    invoke-virtual {v0}, Landroid/widget/LinearLayout;->getAlpha()F

    move-result v2

    cmpl-float v1, v2, v1

    if-lez v1, :cond_2

    invoke-static {p0, v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->refresh(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V

    invoke-static {p0, v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->startTicker(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V

    return-void

    :cond_2
    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->stopTicker(Landroid/widget/LinearLayout;)V

    return-void

    :cond_3
    const/16 v1, 0x8

    invoke-virtual {v0, v1}, Landroid/widget/LinearLayout;->setVisibility(I)V

    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->stopTicker(Landroid/widget/LinearLayout;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    goto :goto_0

    :catch_0
    move-exception v0

    const-string v1, "HyperURHeader"

    const-string v2, "onHeaderAlpha failed"

    invoke-static {v1, v2, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :goto_0
    return-void
.end method

.method public static onVisibilityChanged(Landroid/view/View;)V
    .locals 3

    :try_start_0
    instance-of v0, p0, Landroid/view/ViewGroup;

    if-nez v0, :cond_0

    return-void

    :cond_0
    check-cast p0, Landroid/view/ViewGroup;

    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->findContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;

    move-result-object v0

    if-nez v0, :cond_1

    return-void

    :cond_1
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object v1

    invoke-static {v1}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v2

    if-eqz v2, :cond_4

    invoke-static {v1}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isPortraitHeader(Landroid/content/Context;)Z

    move-result v1

    if-nez v1, :cond_2

    goto :goto_0

    :cond_2
    const/4 v1, 0x0

    invoke-virtual {v0, v1}, Landroid/widget/LinearLayout;->setVisibility(I)V

    invoke-virtual {p0}, Landroid/view/ViewGroup;->isAttachedToWindow()Z

    move-result v1

    if-eqz v1, :cond_3

    invoke-virtual {p0}, Landroid/view/ViewGroup;->isShown()Z

    move-result v1

    if-eqz v1, :cond_3

    invoke-virtual {p0}, Landroid/view/ViewGroup;->getAlpha()F

    move-result v1

    const v2, 0x3d4ccccd    # 0.05f

    cmpl-float v1, v1, v2

    if-lez v1, :cond_3

    invoke-virtual {v0}, Landroid/widget/LinearLayout;->getAlpha()F

    move-result v1

    cmpl-float v1, v1, v2

    if-lez v1, :cond_3

    invoke-static {p0, v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->refresh(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V

    invoke-static {p0, v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->startTicker(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V

    return-void

    :cond_3
    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->stopTicker(Landroid/widget/LinearLayout;)V

    return-void

    :cond_4
    :goto_0
    const/16 v1, 0x8

    invoke-virtual {v0, v1}, Landroid/widget/LinearLayout;->setVisibility(I)V

    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->stopTicker(Landroid/widget/LinearLayout;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    goto :goto_1

    :catch_0
    move-exception v0

    const-string v1, "HyperURHeader"

    const-string v2, "onVisibilityChanged failed"

    invoke-static {v1, v2, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :goto_1
    return-void
.end method

.method public static onDetached(Landroid/view/View;)V
    .locals 1

    :try_start_0
    instance-of v0, p0, Landroid/view/ViewGroup;

    if-eqz v0, :cond_0

    check-cast p0, Landroid/view/ViewGroup;

    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->findContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;

    move-result-object p0

    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->stopTicker(Landroid/widget/LinearLayout;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    :cond_0
    return-void
.end method

.method static onTick(Landroid/view/ViewGroup;Ljava/lang/Runnable;)V
    .locals 3

    :try_start_0
    invoke-static {p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->findContainer(Landroid/view/ViewGroup;)Landroid/widget/LinearLayout;

    move-result-object v0

    if-nez v0, :cond_0

    return-void

    :cond_0
    invoke-virtual {p0}, Landroid/view/ViewGroup;->isAttachedToWindow()Z

    move-result v1

    if-eqz v1, :cond_2

    invoke-virtual {p0}, Landroid/view/ViewGroup;->isShown()Z

    move-result v1

    if-eqz v1, :cond_2

    invoke-virtual {p0}, Landroid/view/ViewGroup;->getAlpha()F

    move-result v1

    const v2, 0x3d4ccccd    # 0.05f

    cmpl-float v1, v1, v2

    if-lez v1, :cond_2

    invoke-virtual {v0}, Landroid/widget/LinearLayout;->getAlpha()F

    move-result v1

    cmpl-float v1, v1, v2

    if-lez v1, :cond_2

    invoke-virtual {p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object v1

    invoke-static {v1}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v2

    if-eqz v2, :cond_1

    invoke-static {v1}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->isPortraitHeader(Landroid/content/Context;)Z

    move-result v1

    if-eqz v1, :cond_1

    const/4 v1, 0x0

    invoke-virtual {v0, v1}, Landroid/widget/LinearLayout;->setVisibility(I)V

    invoke-static {p0, v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->refresh(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V

    invoke-static {}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->getHandler()Landroid/os/Handler;

    move-result-object v0

    const-wide/16 v1, 0x7d0

    invoke-virtual {v0, p1, v1, v2}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    return-void

    :cond_1
    const/16 v1, 0x8

    invoke-virtual {v0, v1}, Landroid/widget/LinearLayout;->setVisibility(I)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    :cond_2
    return-void
.end method

.method private static refresh(Landroid/view/ViewGroup;Landroid/widget/LinearLayout;)V
    .locals 5

    :try_start_0
    invoke-virtual {p1}, Landroid/widget/LinearLayout;->getChildCount()I

    move-result v0

    const/4 v1, 0x2

    if-ge v0, v1, :cond_0

    return-void

    :cond_0
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object v0

    const/4 v1, 0x0

    invoke-virtual {p1, v1}, Landroid/widget/LinearLayout;->getChildAt(I)Landroid/view/View;

    move-result-object v1

    check-cast v1, Landroid/widget/TextView;

    const/4 v2, 0x1

    invoke-virtual {p1, v2}, Landroid/widget/LinearLayout;->getChildAt(I)Landroid/view/View;

    move-result-object v2

    check-cast v2, Landroid/widget/TextView;

    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->readSignature(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v3

    invoke-virtual {v1}, Landroid/widget/TextView;->getText()Ljava/lang/CharSequence;

    move-result-object v4

    invoke-static {v4, v3}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z

    move-result v4

    if-nez v4, :cond_1

    invoke-virtual {v1, v3}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    :cond_1
    invoke-static {v0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->buildStatsText(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v3

    invoke-virtual {v2}, Landroid/widget/TextView;->getText()Ljava/lang/CharSequence;

    move-result-object v4

    invoke-static {v4, v3}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z

    move-result v4

    if-nez v4, :cond_2

    invoke-virtual {v2, v3}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    goto :goto_0

    :catch_0
    move-exception v0

    const-string v1, "HyperURHeader"

    const-string v2, "refresh failed"

    invoke-static {v1, v2, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_2
    :goto_0
    return-void
.end method

.method private static readSignature(Landroid/content/Context;)Ljava/lang/String;
    .locals 2

    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    const-string v1, "hyperur_cc_header_signature"

    invoke-static {v0, v1}, Landroid/provider/Settings$System;->getString(Landroid/content/ContentResolver;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    if-eqz v0, :cond_0

    invoke-virtual {v0}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/String;->isEmpty()Z

    move-result v1
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    if-nez v1, :cond_0

    return-object v0

    :catch_0
    :cond_0
    const-string v0, "HyperUR"

    return-object v0
.end method

.method private static buildStatsText(Landroid/content/Context;)Ljava/lang/String;
    .locals 10

    new-instance v0, Ljava/lang/StringBuilder;

    const/16 v1, 0x28

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(I)V

    const/4 v1, 0x0

    :try_start_0
    new-instance v2, Landroid/content/IntentFilter;

    const-string v3, "android.intent.action.BATTERY_CHANGED"

    invoke-direct {v2, v3}, Landroid/content/IntentFilter;-><init>(Ljava/lang/String;)V

    invoke-virtual {p0, v1, v2}, Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;)Landroid/content/Intent;

    move-result-object v1
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    const/4 v2, 0x0

    const/4 v3, -0x1

    const/4 v4, 0x0

    const/4 v5, 0x0

    if-eqz v1, :cond_0

    const-string v6, "temperature"

    invoke-virtual {v1, v6, v2}, Landroid/content/Intent;->getIntExtra(Ljava/lang/String;I)I

    move-result v2

    const-string v6, "status"

    invoke-virtual {v1, v6, v3}, Landroid/content/Intent;->getIntExtra(Ljava/lang/String;I)I

    move-result v3

    const-string v6, "plugged"

    invoke-virtual {v1, v6, v4}, Landroid/content/Intent;->getIntExtra(Ljava/lang/String;I)I

    move-result v4

    const-string v6, "voltage"

    invoke-virtual {v1, v6, v5}, Landroid/content/Intent;->getIntExtra(Ljava/lang/String;I)I

    move-result v5

    :cond_0
    if-lez v2, :cond_1

    div-int/lit8 v6, v2, 0xa

    rem-int/lit8 v7, v2, 0xa

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const/16 v6, 0x2e

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    invoke-virtual {v0, v7}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v6, "\u00b0C"

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    goto :goto_0

    :cond_1
    const-string v6, "--\u00b0C"

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    :goto_0
    const-string v6, " \u00b7 "

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const/4 v6, 0x2

    if-eq v3, v6, :cond_2

    if-eqz v4, :cond_8

    :cond_2
    int-to-float v6, v5

    const v7, 0x186a0

    if-le v5, v7, :cond_3

    const v7, 0x49742400    # 1000000.0f

    div-float/2addr v6, v7

    goto :goto_1

    :cond_3
    const/16 v7, 0x64

    if-le v5, v7, :cond_4

    const/high16 v7, 0x447a0000    # 1000.0f

    div-float/2addr v6, v7

    :cond_4
    :goto_1
    const/4 v7, 0x0

    :try_start_1
    const-string v8, "batterymanager"

    invoke-virtual {p0, v8}, Landroid/content/Context;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v8

    instance-of v9, v8, Landroid/os/BatteryManager;

    if-eqz v9, :cond_5

    check-cast v8, Landroid/os/BatteryManager;

    const/4 v9, 0x2

    invoke-virtual {v8, v9}, Landroid/os/BatteryManager;->getIntProperty(I)I

    move-result v8

    const/high16 v9, -0x80000000

    if-eq v8, v9, :cond_5

    invoke-static {v8}, Ljava/lang/Math;->abs(I)I

    move-result v7
    :try_end_1
    .catch Ljava/lang/Throwable; {:try_start_1 .. :try_end_1} :catch_1

    :catch_1
    :cond_5
    int-to-float v7, v7

    const v8, 0x49742400    # 1000000.0f

    div-float/2addr v7, v8

    mul-float/2addr v6, v7

    const-string v7, "\u26a1"

    invoke-virtual {v0, v7}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const v7, 0x411f3333    # 9.95f

    cmpl-float v7, v6, v7

    if-ltz v7, :cond_6

    invoke-static {v6}, Ljava/lang/Math;->round(F)I

    move-result v6

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    goto :goto_2

    :cond_6
    const v7, 0x3d4ccccd    # 0.05f

    cmpl-float v7, v6, v7

    if-ltz v7, :cond_7

    const/high16 v7, 0x41200000    # 10.0f

    mul-float/2addr v6, v7

    invoke-static {v6}, Ljava/lang/Math;->round(F)I

    move-result v6

    div-int/lit8 v7, v6, 0xa

    rem-int/lit8 v6, v6, 0xa

    invoke-virtual {v0, v7}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const/16 v7, 0x2e

    invoke-virtual {v0, v7}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    goto :goto_2

    :cond_7
    const/16 v6, 0x30

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    :goto_2
    const/16 v6, 0x57

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    goto :goto_3

    :cond_8
    const-string v6, "0W"

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    :goto_3
    const-string v6, " \u00b7 "

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    :try_start_2
    const-string v6, "activity"

    invoke-virtual {p0, v6}, Landroid/content/Context;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v6

    instance-of v7, v6, Landroid/app/ActivityManager;

    if-eqz v7, :cond_9

    check-cast v6, Landroid/app/ActivityManager;

    new-instance v7, Landroid/app/ActivityManager$MemoryInfo;

    invoke-direct {v7}, Landroid/app/ActivityManager$MemoryInfo;-><init>()V

    invoke-virtual {v6, v7}, Landroid/app/ActivityManager;->getMemoryInfo(Landroid/app/ActivityManager$MemoryInfo;)V

    iget-wide v6, v7, Landroid/app/ActivityManager$MemoryInfo;->availMem:J

    const-wide/16 v8, 0xa

    mul-long/2addr v6, v8

    const-wide/32 v8, 0x40000000

    div-long/2addr v6, v8

    long-to-int v6, v6

    div-int/lit8 v7, v6, 0xa

    rem-int/lit8 v6, v6, 0xa

    invoke-virtual {v0, v7}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const/16 v7, 0x2e

    invoke-virtual {v0, v7}, Ljava/lang/StringBuilder;->append(C)Ljava/lang/StringBuilder;

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v6, "GB"

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    goto :goto_4

    :cond_9
    const-string v6, "--GB"

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    :try_end_2
    .catch Ljava/lang/Throwable; {:try_start_2 .. :try_end_2} :catch_2

    goto :goto_4

    :catch_2
    const-string v6, "--GB"

    invoke-virtual {v0, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    :goto_4
    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    return-object v0
.end method
