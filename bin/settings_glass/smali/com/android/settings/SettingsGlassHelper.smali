.class public Lcom/android/settings/SettingsGlassHelper;
.super Ljava/lang/Object;
.source "SettingsGlassHelper.java"


# static fields
.field private static final BG_VIEW_TAG:Ljava/lang/String; = "ur_glass_bg_view"

.field private static final DEFAULT_TRANSPARENCY:I = 0x23

.field public static final KEY_ENABLED:Ljava/lang/String; = "hyperur_settings_glass_enabled"

.field public static final KEY_TRANSPARENCY:Ljava/lang/String; = "hyperur_settings_glass_transparency"

.field private static final MAX_WALLPAPER_DIM:I = 0x640

.field private static final sActivities:Ljava/util/WeakHashMap;

.field private static sAppContext:Landroid/content/Context;

.field private static sCachedWallpaper:Landroid/graphics/Bitmap;

.field private static sCachedWallpaperId:I

.field private static volatile sEnabled:Z

.field private static sInitialized:Z

.field private static volatile sTransparency:I


# direct methods
.method static constructor <clinit>()V
    .locals 1

    new-instance v0, Ljava/util/WeakHashMap;

    invoke-direct {v0}, Ljava/util/WeakHashMap;-><init>()V

    sput-object v0, Lcom/android/settings/SettingsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    const/4 v0, 0x0

    sput-boolean v0, Lcom/android/settings/SettingsGlassHelper;->sInitialized:Z

    sput-boolean v0, Lcom/android/settings/SettingsGlassHelper;->sEnabled:Z

    const/16 v0, 0x23

    sput v0, Lcom/android/settings/SettingsGlassHelper;->sTransparency:I

    const/4 v0, 0x0

    sput-object v0, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    const/high16 v0, -0x80000000

    sput v0, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaperId:I

    return-void
.end method

.method public constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method public static init(Landroid/app/Application;)V
    .locals 5

    if-nez p0, :cond_0

    return-void

    :cond_0
    sget-boolean v0, Lcom/android/settings/SettingsGlassHelper;->sInitialized:Z

    if-eqz v0, :cond_1

    return-void

    :cond_1
    const/4 v0, 0x1

    sput-boolean v0, Lcom/android/settings/SettingsGlassHelper;->sInitialized:Z

    invoke-virtual {p0}, Landroid/app/Application;->getApplicationContext()Landroid/content/Context;

    move-result-object v0

    if-nez v0, :cond_2

    move-object v0, p0

    :cond_2
    sput-object v0, Lcom/android/settings/SettingsGlassHelper;->sAppContext:Landroid/content/Context;

    invoke-static {v0}, Lcom/android/settings/SettingsGlassHelper;->reloadSettings(Landroid/content/Context;)V

    :try_start_0
    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v1

    if-eqz v1, :cond_4

    new-instance v2, Lcom/android/settings/SettingsGlassHelper$1;

    new-instance v3, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v4

    invoke-direct {v3, v4}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    invoke-direct {v2, v3}, Lcom/android/settings/SettingsGlassHelper$1;-><init>(Landroid/os/Handler;)V

    const-string v3, "hyperur_settings_glass_enabled"

    invoke-static {v3}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v3

    const/4 v4, 0x0

    if-eqz v3, :cond_3

    invoke-virtual {v1, v3, v4, v2}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    :cond_3
    const-string v3, "hyperur_settings_glass_transparency"

    invoke-static {v3}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v3

    if-eqz v3, :cond_4

    invoke-virtual {v1, v3, v4, v2}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    :cond_4
    :try_start_1
    new-instance v1, Lcom/android/settings/SettingsGlassHelper$2;

    invoke-direct {v1}, Lcom/android/settings/SettingsGlassHelper$2;-><init>()V

    invoke-virtual {p0, v1}, Landroid/app/Application;->registerActivityLifecycleCallbacks(Landroid/app/Application$ActivityLifecycleCallbacks;)V
    :try_end_1
    .catch Ljava/lang/Throwable; {:try_start_1 .. :try_end_1} :catch_1

    :catch_1
    return-void
.end method

.method public static isEnabled()Z
    .locals 1

    sget-boolean v0, Lcom/android/settings/SettingsGlassHelper;->sEnabled:Z

    return v0
.end method

.method public static reloadSettings(Landroid/content/Context;)V
    .locals 4

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    if-nez v0, :cond_1

    return-void

    :cond_1
    const-string v1, "hyperur_settings_glass_enabled"

    const/4 v2, 0x0

    invoke-static {v0, v1, v2}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v1

    if-eqz v1, :cond_2

    const/4 v1, 0x1

    goto :goto_0

    :cond_2
    const/4 v1, 0x0

    :goto_0
    sput-boolean v1, Lcom/android/settings/SettingsGlassHelper;->sEnabled:Z

    const-string v1, "hyperur_settings_glass_transparency"

    const/16 v3, 0x23

    invoke-static {v0, v1, v3}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v1

    if-gez v1, :cond_3

    move v1, v2

    :cond_3
    const/16 v2, 0x64

    if-le v1, v2, :cond_4

    move v1, v2

    :cond_4
    sput v1, Lcom/android/settings/SettingsGlassHelper;->sTransparency:I
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    return-void
.end method

.method public static onSettingsChanged()V
    .locals 3

    :try_start_0
    sget-object v0, Lcom/android/settings/SettingsGlassHelper;->sAppContext:Landroid/content/Context;

    if-eqz v0, :cond_0

    invoke-static {v0}, Lcom/android/settings/SettingsGlassHelper;->reloadSettings(Landroid/content/Context;)V

    :cond_0
    new-instance v0, Ljava/util/ArrayList;

    sget-object v1, Lcom/android/settings/SettingsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    invoke-virtual {v1}, Ljava/util/WeakHashMap;->keySet()Ljava/util/Set;

    move-result-object v1

    invoke-direct {v0, v1}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V

    invoke-virtual {v0}, Ljava/util/ArrayList;->iterator()Ljava/util/Iterator;

    move-result-object v0

    :cond_1
    :goto_0
    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z

    move-result v1

    if-eqz v1, :cond_2

    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Landroid/app/Activity;

    if-eqz v1, :cond_1

    invoke-virtual {v1}, Landroid/app/Activity;->isFinishing()Z

    move-result v2

    if-nez v2, :cond_1

    invoke-virtual {v1}, Landroid/app/Activity;->isDestroyed()Z

    move-result v2

    if-nez v2, :cond_1

    invoke-static {v1}, Lcom/android/settings/SettingsGlassHelper;->applyToActivity(Landroid/app/Activity;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    goto :goto_0

    :catch_0
    :cond_2
    return-void
.end method

.method public static trackActivity(Landroid/app/Activity;Z)V
    .locals 2

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    sget-object v0, Lcom/android/settings/SettingsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    invoke-virtual {v0, p0}, Ljava/util/WeakHashMap;->containsKey(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :cond_1

    sget-object v1, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;

    invoke-virtual {v0, p0, v1}, Ljava/util/WeakHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    :cond_1
    if-eqz p1, :cond_2

    invoke-static {p0}, Lcom/android/settings/SettingsGlassHelper;->reloadSettings(Landroid/content/Context;)V

    :cond_2
    invoke-static {p0}, Lcom/android/settings/SettingsGlassHelper;->applyToActivity(Landroid/app/Activity;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    return-void
.end method

.method public static untrackActivity(Landroid/app/Activity;)V
    .locals 1

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    sget-object v0, Lcom/android/settings/SettingsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    invoke-virtual {v0, p0}, Ljava/util/WeakHashMap;->remove(Ljava/lang/Object;)Ljava/lang/Object;
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    return-void
.end method

.method private static loadWallpaperBitmap(Landroid/content/Context;)Landroid/graphics/Bitmap;
    .locals 7

    if-nez p0, :cond_0

    sget-object v0, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    return-object v0

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getApplicationContext()Landroid/content/Context;

    move-result-object v0

    if-nez v0, :cond_1

    move-object v0, p0

    :cond_1
    invoke-static {v0}, Landroid/app/WallpaperManager;->getInstance(Landroid/content/Context;)Landroid/app/WallpaperManager;

    move-result-object v0

    if-nez v0, :cond_2

    sget-object v0, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    return-object v0

    :cond_2
    const/4 v1, 0x1

    invoke-virtual {v0, v1}, Landroid/app/WallpaperManager;->getWallpaperId(I)I

    move-result v2

    sget-object v3, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    if-eqz v3, :cond_3

    invoke-virtual {v3}, Landroid/graphics/Bitmap;->isRecycled()Z

    move-result v4

    if-nez v4, :cond_3

    sget v4, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaperId:I

    if-ne v2, v4, :cond_3

    return-object v3

    :cond_3
    invoke-virtual {v0}, Landroid/app/WallpaperManager;->getDrawable()Landroid/graphics/drawable/Drawable;

    move-result-object v0

    if-nez v0, :cond_4

    sget-object v0, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    return-object v0

    :cond_4
    const/4 v3, 0x0

    instance-of v4, v0, Landroid/graphics/drawable/BitmapDrawable;

    if-eqz v4, :cond_5

    move-object v3, v0

    check-cast v3, Landroid/graphics/drawable/BitmapDrawable;

    invoke-virtual {v3}, Landroid/graphics/drawable/BitmapDrawable;->getBitmap()Landroid/graphics/Bitmap;

    move-result-object v3

    :cond_5
    if-eqz v3, :cond_7

    invoke-virtual {v3}, Landroid/graphics/Bitmap;->getWidth()I

    move-result v4

    invoke-virtual {v3}, Landroid/graphics/Bitmap;->getHeight()I

    move-result v5

    const/16 v6, 0x640

    if-gt v4, v6, :cond_6

    if-le v5, v6, :cond_b

    :cond_6
    invoke-static {v4, v5}, Ljava/lang/Math;->max(II)I

    move-result v0

    int-to-float v6, v6

    int-to-float v0, v0

    div-float/2addr v6, v0

    int-to-float v0, v4

    mul-float/2addr v0, v6

    float-to-int v0, v0

    invoke-static {v1, v0}, Ljava/lang/Math;->max(II)I

    move-result v0

    int-to-float v4, v5

    mul-float/2addr v4, v6

    float-to-int v4, v4

    invoke-static {v1, v4}, Ljava/lang/Math;->max(II)I

    move-result v4

    invoke-static {v3, v0, v4, v1}, Landroid/graphics/Bitmap;->createScaledBitmap(Landroid/graphics/Bitmap;IIZ)Landroid/graphics/Bitmap;

    move-result-object v3

    goto :goto_0

    :cond_7
    invoke-virtual {v0}, Landroid/graphics/drawable/Drawable;->getIntrinsicWidth()I

    move-result v3

    invoke-virtual {v0}, Landroid/graphics/drawable/Drawable;->getIntrinsicHeight()I

    move-result v4

    if-gtz v3, :cond_8

    const/16 v3, 0x438

    :cond_8
    if-gtz v4, :cond_9

    const/16 v4, 0x780

    :cond_9
    const/16 v5, 0x640

    if-gt v3, v5, :cond_a

    if-le v4, v5, :cond_c

    :cond_a
    invoke-static {v3, v4}, Ljava/lang/Math;->max(II)I

    move-result v6

    int-to-float v5, v5

    int-to-float v6, v6

    div-float/2addr v5, v6

    int-to-float v3, v3

    mul-float/2addr v3, v5

    float-to-int v3, v3

    invoke-static {v1, v3}, Ljava/lang/Math;->max(II)I

    move-result v3

    int-to-float v4, v4

    mul-float/2addr v4, v5

    float-to-int v4, v4

    invoke-static {v1, v4}, Ljava/lang/Math;->max(II)I

    move-result v4

    :cond_c
    sget-object v1, Landroid/graphics/Bitmap$Config;->ARGB_8888:Landroid/graphics/Bitmap$Config;

    invoke-static {v3, v4, v1}, Landroid/graphics/Bitmap;->createBitmap(IILandroid/graphics/Bitmap$Config;)Landroid/graphics/Bitmap;

    move-result-object v1

    new-instance v5, Landroid/graphics/Canvas;

    invoke-direct {v5, v1}, Landroid/graphics/Canvas;-><init>(Landroid/graphics/Bitmap;)V

    const/4 v6, 0x0

    invoke-virtual {v0, v6, v6, v3, v4}, Landroid/graphics/drawable/Drawable;->setBounds(IIII)V

    invoke-virtual {v0, v5}, Landroid/graphics/drawable/Drawable;->draw(Landroid/graphics/Canvas;)V

    move-object v3, v1

    :cond_b
    :goto_0
    if-eqz v3, :cond_d

    sput-object v3, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    sput v2, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaperId:I
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    return-object v3

    :catch_0
    :cond_d
    sget-object v0, Lcom/android/settings/SettingsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    return-object v0
.end method

.method private static findBgView(Landroid/view/ViewGroup;)Landroid/widget/ImageView;
    .locals 5

    const/4 v0, 0x0

    if-nez p0, :cond_0

    return-object v0

    :cond_0
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v1

    const/4 v2, 0x0

    :goto_0
    if-ge v2, v1, :cond_2

    invoke-virtual {p0, v2}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v3

    if-eqz v3, :cond_1

    const-string v4, "ur_glass_bg_view"

    invoke-virtual {v3}, Landroid/view/View;->getTag()Ljava/lang/Object;

    move-result-object v0

    invoke-virtual {v4, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_1

    instance-of v0, v3, Landroid/widget/ImageView;

    if-eqz v0, :cond_1

    check-cast v3, Landroid/widget/ImageView;

    return-object v3

    :cond_1
    const/4 v0, 0x0

    add-int/lit8 v2, v2, 0x1

    goto :goto_0

    :cond_2
    return-object v0
.end method

.method public static applyToActivity(Landroid/app/Activity;)V
    .locals 9

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/app/Activity;->getWindow()Landroid/view/Window;

    move-result-object v0

    if-nez v0, :cond_1

    return-void

    :cond_1
    invoke-virtual {v0}, Landroid/view/Window;->isFloating()Z

    move-result v1

    if-eqz v1, :cond_2

    return-void

    :cond_2
    invoke-virtual {v0}, Landroid/view/Window;->getDecorView()Landroid/view/View;

    move-result-object v1

    instance-of v2, v1, Landroid/view/ViewGroup;

    if-nez v2, :cond_3

    return-void

    :cond_3
    check-cast v1, Landroid/view/ViewGroup;

    invoke-virtual {p0}, Landroid/app/Activity;->getResources()Landroid/content/res/Resources;

    move-result-object v2

    invoke-virtual {v2}, Landroid/content/res/Resources;->getConfiguration()Landroid/content/res/Configuration;

    move-result-object v2

    iget v2, v2, Landroid/content/res/Configuration;->uiMode:I

    and-int/lit8 v2, v2, 0x30

    const/16 v3, 0x20

    const/4 v4, 0x0

    if-ne v2, v3, :cond_4

    const/4 v2, 0x1

    goto :goto_0

    :cond_4
    move v2, v4

    :goto_0
    if-eqz v2, :cond_5

    const/high16 v3, -0x1000000

    goto :goto_1

    :cond_5
    const v3, -0x80809

    :goto_1
    sget-boolean v5, Lcom/android/settings/SettingsGlassHelper;->sEnabled:Z

    if-nez v5, :cond_8

    sget-object v5, Lcom/android/settings/SettingsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    invoke-virtual {v5, p0}, Ljava/util/WeakHashMap;->get(Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v6

    sget-object v7, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    invoke-virtual {v7, v6}, Ljava/lang/Boolean;->equals(Ljava/lang/Object;)Z

    move-result v6

    if-nez v6, :cond_6

    return-void

    :cond_6
    sget-object v6, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;

    invoke-virtual {v5, p0, v6}, Ljava/util/WeakHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    invoke-static {v1}, Lcom/android/settings/SettingsGlassHelper;->findBgView(Landroid/view/ViewGroup;)Landroid/widget/ImageView;

    move-result-object v5

    if-eqz v5, :cond_7

    const/16 v6, 0x8

    invoke-virtual {v5, v6}, Landroid/widget/ImageView;->setVisibility(I)V

    const/4 v6, 0x0

    invoke-virtual {v5, v6}, Landroid/widget/ImageView;->setRenderEffect(Landroid/graphics/RenderEffect;)V

    :cond_7
    new-instance v5, Landroid/graphics/drawable/ColorDrawable;

    invoke-direct {v5, v3}, Landroid/graphics/drawable/ColorDrawable;-><init>(I)V

    invoke-virtual {v0, v5}, Landroid/view/Window;->setBackgroundDrawable(Landroid/graphics/drawable/Drawable;)V

    invoke-virtual {v0, v3}, Landroid/view/Window;->setNavigationBarColor(I)V

    invoke-static {v1}, Lcom/android/settings/SettingsGlassHelper;->invalidateTree(Landroid/view/View;)V

    return-void

    :cond_8
    sget-object v5, Lcom/android/settings/SettingsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    sget-object v6, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    invoke-virtual {v5, p0, v6}, Ljava/util/WeakHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    sget v5, Lcom/android/settings/SettingsGlassHelper;->sTransparency:I

    if-gez v5, :cond_9

    move v5, v4

    :cond_9
    const/16 v6, 0x64

    if-le v5, v6, :cond_a

    move v5, v6

    :cond_a
    rsub-int/lit8 v5, v5, 0x64

    invoke-static {p0}, Lcom/android/settings/SettingsGlassHelper;->loadWallpaperBitmap(Landroid/content/Context;)Landroid/graphics/Bitmap;

    move-result-object v7

    invoke-static {v1}, Lcom/android/settings/SettingsGlassHelper;->findBgView(Landroid/view/ViewGroup;)Landroid/widget/ImageView;

    move-result-object v8

    if-nez v8, :cond_b

    new-instance v8, Landroid/widget/ImageView;

    invoke-direct {v8, p0}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;)V

    const-string p0, "ur_glass_bg_view"

    invoke-virtual {v8, p0}, Landroid/widget/ImageView;->setTag(Ljava/lang/Object;)V

    sget-object p0, Landroid/widget/ImageView$ScaleType;->CENTER_CROP:Landroid/widget/ImageView$ScaleType;

    invoke-virtual {v8, p0}, Landroid/widget/ImageView;->setScaleType(Landroid/widget/ImageView$ScaleType;)V

    invoke-virtual {v8, v4}, Landroid/widget/ImageView;->setClickable(Z)V

    invoke-virtual {v8, v4}, Landroid/widget/ImageView;->setFocusable(Z)V

    const/4 p0, 0x2

    invoke-virtual {v8, p0}, Landroid/widget/ImageView;->setImportantForAccessibility(I)V

    new-instance p0, Landroid/widget/FrameLayout$LayoutParams;

    const/4 v3, -0x1

    invoke-direct {p0, v3, v3}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v1, v8, v4, p0}, Landroid/view/ViewGroup;->addView(Landroid/view/View;ILandroid/view/ViewGroup$LayoutParams;)V

    :cond_b
    if-eqz v7, :cond_c

    invoke-virtual {v8, v7}, Landroid/widget/ImageView;->setImageBitmap(Landroid/graphics/Bitmap;)V

    invoke-virtual {v8, v4}, Landroid/widget/ImageView;->setVisibility(I)V

    goto :goto_2

    :cond_c
    const/16 p0, 0x8

    invoke-virtual {v8, p0}, Landroid/widget/ImageView;->setVisibility(I)V

    :goto_2
    mul-int/lit8 p0, v5, 0x41

    div-int/2addr p0, v6

    if-lez p0, :cond_d

    int-to-float p0, p0

    sget-object v3, Landroid/graphics/Shader$TileMode;->CLAMP:Landroid/graphics/Shader$TileMode;

    invoke-static {p0, p0, v3}, Landroid/graphics/RenderEffect;->createBlurEffect(FFLandroid/graphics/Shader$TileMode;)Landroid/graphics/RenderEffect;

    move-result-object p0

    invoke-virtual {v8, p0}, Landroid/widget/ImageView;->setRenderEffect(Landroid/graphics/RenderEffect;)V

    goto :goto_3

    :cond_d
    const/4 p0, 0x0

    invoke-virtual {v8, p0}, Landroid/widget/ImageView;->setRenderEffect(Landroid/graphics/RenderEffect;)V

    :goto_3
    if-eqz v2, :cond_e

    mul-int/lit16 p0, v5, 0x99

    div-int/2addr p0, v6

    shl-int/lit8 p0, p0, 0x18

    const v3, 0xa0a0e

    or-int/2addr p0, v3

    const/high16 v3, -0x1000000

    goto :goto_4

    :cond_e
    mul-int/lit16 p0, v5, 0x88

    div-int/2addr p0, v6

    shl-int/lit8 p0, p0, 0x18

    const v3, 0xf5f6fa

    or-int/2addr p0, v3

    const v3, -0x80809

    :goto_4
    new-instance v2, Landroid/graphics/drawable/ColorDrawable;

    invoke-direct {v2, p0}, Landroid/graphics/drawable/ColorDrawable;-><init>(I)V

    invoke-virtual {v8, v2}, Landroid/widget/ImageView;->setForeground(Landroid/graphics/drawable/Drawable;)V

    new-instance p0, Landroid/graphics/drawable/ColorDrawable;

    invoke-direct {p0, v3}, Landroid/graphics/drawable/ColorDrawable;-><init>(I)V

    invoke-virtual {v0, p0}, Landroid/view/Window;->setBackgroundDrawable(Landroid/graphics/drawable/Drawable;)V

    invoke-virtual {v0, v4}, Landroid/view/Window;->setNavigationBarColor(I)V

    invoke-virtual {v0, v4}, Landroid/view/Window;->setStatusBarColor(I)V

    invoke-static {v1}, Lcom/android/settings/SettingsGlassHelper;->invalidateTree(Landroid/view/View;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    return-void
.end method

.method public static adjustCardColor(I)I
    .locals 4

    sget-boolean v0, Lcom/android/settings/SettingsGlassHelper;->sEnabled:Z

    if-nez v0, :cond_0

    return p0

    :cond_0
    ushr-int/lit8 v0, p0, 0x18

    and-int/lit16 v0, v0, 0xff

    if-nez v0, :cond_1

    return p0

    :cond_1
    sget v1, Lcom/android/settings/SettingsGlassHelper;->sTransparency:I

    if-gez v1, :cond_2

    const/4 v1, 0x0

    :cond_2
    const/16 v2, 0x64

    if-le v1, v2, :cond_3

    move v1, v2

    :cond_3
    rsub-int/lit8 v1, v1, 0x64

    mul-int/lit16 v1, v1, 0xcc

    div-int/2addr v1, v2

    mul-int/2addr v0, v1

    div-int/lit16 v0, v0, 0xff

    shl-int/lit8 v0, v0, 0x18

    const v3, 0xffffff

    and-int/2addr p0, v3

    or-int/2addr p0, v0

    return p0
.end method

.method private static invalidateTree(Landroid/view/View;)V
    .locals 3

    if-nez p0, :cond_0

    return-void

    :cond_0
    invoke-virtual {p0}, Landroid/view/View;->invalidate()V

    instance-of v0, p0, Landroid/view/ViewGroup;

    if-eqz v0, :cond_1

    check-cast p0, Landroid/view/ViewGroup;

    invoke-virtual {p0}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v0

    const/4 v1, 0x0

    :goto_0
    if-ge v1, v0, :cond_1

    invoke-virtual {p0, v1}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v2

    invoke-static {v2}, Lcom/android/settings/SettingsGlassHelper;->invalidateTree(Landroid/view/View;)V

    add-int/lit8 v1, v1, 0x1

    goto :goto_0

    :cond_1
    return-void
.end method
