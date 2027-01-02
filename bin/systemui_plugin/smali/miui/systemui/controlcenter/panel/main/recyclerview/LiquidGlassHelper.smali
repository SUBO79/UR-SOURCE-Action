.class public final Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;
.super Ljava/lang/Object;
.source "LiquidGlassHelper.java"


# static fields
.field private static sGlassDefaultToken:Lmiuix/theme/token/ColorBlendToken;


# direct methods
.method public constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method public static applyCardGlass(Landroid/view/View;)V
    .locals 2

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    sget v1, Lmiui/systemui/controlcenter/R$dimen;->control_center_universal_corner_radius:I

    invoke-virtual {v0, v1}, Landroid/content/res/Resources;->getDimension(I)F

    move-result v0

    invoke-static {p0, v0}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->applyGlass(Landroid/view/View;F)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    :catchall_0
    return-void
.end method

.method public static applyGlass(Landroid/view/View;F)V
    .locals 3

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/view/View;->getContext()Landroid/content/Context;

    move-result-object v0

    invoke-static {v0}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v1

    invoke-virtual {p0}, Landroid/view/View;->getForeground()Landroid/graphics/drawable/Drawable;

    move-result-object v2

    if-nez v1, :cond_2

    instance-of v0, v2, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;

    if-eqz v0, :cond_1

    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Landroid/view/View;->setForeground(Landroid/graphics/drawable/Drawable;)V

    :cond_1
    return-void

    :cond_2
    instance-of v1, v2, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;

    if-eqz v1, :cond_3

    check-cast v2, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;

    invoke-virtual {v2, p1}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;->setRadius(F)V

    return-void

    :cond_3
    new-instance v1, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;

    invoke-direct {v1, v0, p1}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassRimDrawable;-><init>(Landroid/content/Context;F)V

    invoke-virtual {p0, v1}, Landroid/view/View;->setForeground(Landroid/graphics/drawable/Drawable;)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    :catchall_0
    return-void
.end method

.method public static applySliderGlass(Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;)V
    .locals 3

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;->getBinding()Lmiui/systemui/controlcenter/databinding/ToggleSliderItemViewBinding;

    move-result-object v0

    iget-object v0, v0, Lmiui/systemui/controlcenter/databinding/ToggleSliderItemViewBinding;->toggleSliderInner:Lmiui/systemui/controlcenter/widget/NoTransformTouchFrameLayout;

    invoke-virtual {p0}, Lmiui/systemui/controlcenter/panel/main/recyclerview/ToggleSliderViewHolder;->getOutlineRadius()F

    move-result v1

    const/4 v2, 0x0

    cmpg-float v2, v1, v2

    if-gtz v2, :cond_1

    invoke-virtual {v0}, Landroid/view/View;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    sget v2, Lmiui/systemui/controlcenter/R$dimen;->control_center_universal_corner_radius:I

    invoke-virtual {v1, v2}, Landroid/content/res/Resources;->getDimension(I)F

    move-result v1

    :cond_1
    invoke-static {v0, v1}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->applyGlass(Landroid/view/View;F)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    :catchall_0
    return-void
.end method

.method public static getDefaultBlendTokenForTarget(Ljava/lang/Object;Lmiuix/theme/token/ColorBlendToken;)Lmiuix/theme/token/ColorBlendToken;
    .locals 2

    const/4 v0, 0x0

    :try_start_0
    instance-of v1, p0, Landroid/view/View;

    if-eqz v1, :cond_0

    check-cast p0, Landroid/view/View;

    invoke-virtual {p0}, Landroid/view/View;->getContext()Landroid/content/Context;

    move-result-object v0

    goto :goto_0

    :cond_0
    instance-of v1, p0, Landroidx/recyclerview/widget/RecyclerView$ViewHolder;

    if-eqz v1, :cond_1

    check-cast p0, Landroidx/recyclerview/widget/RecyclerView$ViewHolder;

    iget-object p0, p0, Landroidx/recyclerview/widget/RecyclerView$ViewHolder;->itemView:Landroid/view/View;

    if-eqz p0, :cond_1

    invoke-virtual {p0}, Landroid/view/View;->getContext()Landroid/content/Context;

    move-result-object v0

    :cond_1
    :goto_0
    invoke-static {v0, p1}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->getDefaultBlendToken(Landroid/content/Context;Lmiuix/theme/token/ColorBlendToken;)Lmiuix/theme/token/ColorBlendToken;

    move-result-object p0
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    return-object p0

    :catchall_0
    return-object p1
.end method

.method public static getDefaultBlendToken(Landroid/content/Context;Lmiuix/theme/token/ColorBlendToken;)Lmiuix/theme/token/ColorBlendToken;
    .locals 4

    :try_start_0
    invoke-static {p0}, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->isEnabled(Landroid/content/Context;)Z

    move-result v0

    if-nez v0, :cond_0

    return-object p1

    :cond_0
    sget-object v0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->sGlassDefaultToken:Lmiuix/theme/token/ColorBlendToken;

    if-nez v0, :cond_1

    new-instance v0, Lmiuix/theme/token/ColorBlendToken$Builder;

    invoke-direct {v0}, Lmiuix/theme/token/ColorBlendToken$Builder;-><init>()V

    const v1, 0x6e808080

    const v2, -0xed6a00

    filled-new-array {v1, v2}, [I

    move-result-object v1

    sget-object v2, Lmiuix/theme/token/BlendModeToken;->LINEAR_LIGHT:Lmiuix/theme/token/BlendModeToken;

    iget v2, v2, Lmiuix/theme/token/BlendModeToken;->value:I

    sget-object v3, Lmiuix/theme/token/BlendModeToken;->LAB:Lmiuix/theme/token/BlendModeToken;

    iget v3, v3, Lmiuix/theme/token/BlendModeToken;->value:I

    filled-new-array {v2, v3}, [I

    move-result-object v2

    invoke-virtual {v0, v1, v2}, Lmiuix/theme/token/ColorBlendToken$Builder;->setConfig([I[I)Lmiuix/theme/token/ColorBlendToken$Builder;

    move-result-object v0

    invoke-virtual {v0}, Lmiuix/theme/token/ColorBlendToken$Builder;->build()Lmiuix/theme/token/ColorBlendToken;

    move-result-object v0

    sput-object v0, Lmiui/systemui/controlcenter/panel/main/recyclerview/LiquidGlassHelper;->sGlassDefaultToken:Lmiuix/theme/token/ColorBlendToken;
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    :cond_1
    if-eqz v0, :cond_2

    return-object v0

    :catchall_0
    :cond_2
    return-object p1
.end method

.method public static isEnabled(Landroid/content/Context;)Z
    .locals 4

    const/4 v0, 0x1

    if-nez p0, :cond_0

    return v0

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v1

    const-string v2, "hyperur_cc_liquid_glass"

    invoke-static {v1, v2, v0}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v1
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    if-eqz v1, :cond_1

    goto :goto_0

    :cond_1
    const/4 v0, 0x0

    :goto_0
    return v0

    :catchall_0
    return v0
.end method
