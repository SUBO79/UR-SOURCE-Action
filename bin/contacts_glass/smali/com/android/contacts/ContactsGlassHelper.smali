.class public Lcom/android/contacts/ContactsGlassHelper;
.super Ljava/lang/Object;
.source "ContactsGlassHelper.java"


# static fields
.field private static final BG_VIEW_TAG:Ljava/lang/String; = "ur_glass_bg_view"

.field private static final DEFAULT_TRANSPARENCY:I = 0x23

.field public static final KEY_ENABLED:Ljava/lang/String; = "hyperur_contacts_mms_glass_enabled"

.field public static final KEY_TRANSPARENCY:Ljava/lang/String; = "hyperur_contacts_mms_glass_transparency"

.field private static final MAX_DEPTH:I = 0x14

.field private static final MAX_WALLPAPER_DIM:I = 0x640

.field private static final TAG_CARD_ALPHA:I = 0x200f003

.field private static final TAG_LISTENER_ATTACHED:I = 0x200f002

.field private static final TAG_ORIG_BG:I = 0x200f001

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

    sput-object v0, Lcom/android/contacts/ContactsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    const/4 v0, 0x0

    sput-boolean v0, Lcom/android/contacts/ContactsGlassHelper;->sInitialized:Z

    sput-boolean v0, Lcom/android/contacts/ContactsGlassHelper;->sEnabled:Z

    const/16 v0, 0x23

    sput v0, Lcom/android/contacts/ContactsGlassHelper;->sTransparency:I

    const/4 v0, 0x0

    sput-object v0, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    const/high16 v0, -0x80000000

    sput v0, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaperId:I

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
    sget-boolean v0, Lcom/android/contacts/ContactsGlassHelper;->sInitialized:Z

    if-eqz v0, :cond_1

    return-void

    :cond_1
    const/4 v0, 0x1

    sput-boolean v0, Lcom/android/contacts/ContactsGlassHelper;->sInitialized:Z

    invoke-virtual {p0}, Landroid/app/Application;->getApplicationContext()Landroid/content/Context;

    move-result-object v0

    if-nez v0, :cond_2

    move-object v0, p0

    :cond_2
    sput-object v0, Lcom/android/contacts/ContactsGlassHelper;->sAppContext:Landroid/content/Context;

    invoke-static {v0}, Lcom/android/contacts/ContactsGlassHelper;->reloadSettings(Landroid/content/Context;)V

    :try_start_0
    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v1

    if-eqz v1, :cond_4

    new-instance v2, Lcom/android/contacts/ContactsGlassHelper$1;

    new-instance v3, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v4

    invoke-direct {v3, v4}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    invoke-direct {v2, v3}, Lcom/android/contacts/ContactsGlassHelper$1;-><init>(Landroid/os/Handler;)V

    const-string v3, "hyperur_contacts_mms_glass_enabled"

    invoke-static {v3}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v3

    const/4 v4, 0x0

    if-eqz v3, :cond_3

    invoke-virtual {v1, v3, v4, v2}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    :cond_3
    const-string v3, "hyperur_contacts_mms_glass_transparency"

    invoke-static {v3}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v3

    if-eqz v3, :cond_3a

    invoke-virtual {v1, v3, v4, v2}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    :cond_3a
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
    new-instance v1, Lcom/android/contacts/ContactsGlassHelper$2;

    invoke-direct {v1}, Lcom/android/contacts/ContactsGlassHelper$2;-><init>()V

    invoke-virtual {p0, v1}, Landroid/app/Application;->registerActivityLifecycleCallbacks(Landroid/app/Application$ActivityLifecycleCallbacks;)V
    :try_end_1
    .catch Ljava/lang/Throwable; {:try_start_1 .. :try_end_1} :catch_1

    :catch_1
    return-void
.end method

.method public static isEnabled()Z
    .locals 1

    sget-boolean v0, Lcom/android/contacts/ContactsGlassHelper;->sEnabled:Z

    return v0
.end method

.method public static getCardAlpha()I
    .locals 2

    sget v0, Lcom/android/contacts/ContactsGlassHelper;->sTransparency:I

    if-gez v0, :cond_0

    const/4 v0, 0x0

    :cond_0
    const/16 v1, 0x64

    if-le v0, v1, :cond_1

    move v0, v1

    :cond_1
    rsub-int/lit8 v0, v0, 0x64

    mul-int/lit16 v0, v0, 0xcc

    div-int/2addr v0, v1

    return v0
.end method

.method public static getLayerCardAlpha()I
    .locals 1

    sget-boolean v0, Lcom/android/contacts/ContactsGlassHelper;->sEnabled:Z

    if-nez v0, :cond_0

    const/16 v0, 0xff

    return v0

    :cond_0
    invoke-static {}, Lcom/android/contacts/ContactsGlassHelper;->getCardAlpha()I

    move-result v0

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
    const-string v1, "hyperur_contacts_mms_glass_enabled"

    const/4 v2, 0x0

    invoke-static {v0, v1, v2}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v1

    if-eqz v1, :cond_2

    const/4 v1, 0x1

    goto :goto_0

    :cond_2
    const/4 v1, 0x0

    :goto_0
    sput-boolean v1, Lcom/android/contacts/ContactsGlassHelper;->sEnabled:Z

    const-string v1, "hyperur_contacts_mms_glass_transparency"

    const/4 v3, -0x1

    invoke-static {v0, v1, v3}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v1

    if-gez v1, :cond_2a

    const-string v1, "hyperur_settings_glass_transparency"

    const/16 v3, 0x23

    invoke-static {v0, v1, v3}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v1

    :cond_2a
    if-gez v1, :cond_3

    move v1, v2

    :cond_3
    const/16 v2, 0x64

    if-le v1, v2, :cond_4

    move v1, v2

    :cond_4
    sput v1, Lcom/android/contacts/ContactsGlassHelper;->sTransparency:I
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    return-void
.end method

.method public static onSettingsChanged()V
    .locals 3

    :try_start_0
    sget-object v0, Lcom/android/contacts/ContactsGlassHelper;->sAppContext:Landroid/content/Context;

    if-eqz v0, :cond_0

    invoke-static {v0}, Lcom/android/contacts/ContactsGlassHelper;->reloadSettings(Landroid/content/Context;)V

    :cond_0
    new-instance v0, Ljava/util/ArrayList;

    sget-object v1, Lcom/android/contacts/ContactsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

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

    invoke-static {v1}, Lcom/android/contacts/ContactsGlassHelper;->applyToActivity(Landroid/app/Activity;)V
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
    sget-object v0, Lcom/android/contacts/ContactsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    invoke-virtual {v0, p0}, Ljava/util/WeakHashMap;->containsKey(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :cond_1

    sget-object v1, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;

    invoke-virtual {v0, p0, v1}, Ljava/util/WeakHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    :cond_1
    if-eqz p1, :cond_2

    invoke-static {p0}, Lcom/android/contacts/ContactsGlassHelper;->reloadSettings(Landroid/content/Context;)V

    :cond_2
    invoke-static {p0}, Lcom/android/contacts/ContactsGlassHelper;->applyToActivity(Landroid/app/Activity;)V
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
    sget-object v0, Lcom/android/contacts/ContactsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    invoke-virtual {v0, p0}, Ljava/util/WeakHashMap;->remove(Ljava/lang/Object;)Ljava/lang/Object;
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    return-void
.end method

.method private static loadWallpaperBitmap(Landroid/content/Context;)Landroid/graphics/Bitmap;
    .locals 7

    if-nez p0, :cond_0

    sget-object v0, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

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

    sget-object v0, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    return-object v0

    :cond_2
    const/4 v1, 0x1

    invoke-virtual {v0, v1}, Landroid/app/WallpaperManager;->getWallpaperId(I)I

    move-result v2

    sget-object v3, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    if-eqz v3, :cond_3

    invoke-virtual {v3}, Landroid/graphics/Bitmap;->isRecycled()Z

    move-result v4

    if-nez v4, :cond_3

    sget v4, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaperId:I

    if-ne v2, v4, :cond_3

    return-object v3

    :cond_3
    invoke-virtual {v0}, Landroid/app/WallpaperManager;->getDrawable()Landroid/graphics/drawable/Drawable;

    move-result-object v0

    if-nez v0, :cond_4

    sget-object v0, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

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

    sput-object v3, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

    sput v2, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaperId:I
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    return-object v3

    :catch_0
    :cond_d
    sget-object v0, Lcom/android/contacts/ContactsGlassHelper;->sCachedWallpaper:Landroid/graphics/Bitmap;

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

.method private static isOpaqueNeutralColor(I)Z
    .locals 6

    ushr-int/lit8 v0, p0, 0x18

    and-int/lit16 v0, v0, 0xff

    const/16 v1, 0xe0

    const/4 v2, 0x0

    if-ge v0, v1, :cond_0

    return v2

    :cond_0
    ushr-int/lit8 v0, p0, 0x10

    and-int/lit16 v0, v0, 0xff

    ushr-int/lit8 v1, p0, 0x8

    and-int/lit16 v1, v1, 0xff

    and-int/lit16 v3, p0, 0xff

    invoke-static {v0, v1}, Ljava/lang/Math;->max(II)I

    move-result v4

    invoke-static {v4, v3}, Ljava/lang/Math;->max(II)I

    move-result v4

    invoke-static {v0, v1}, Ljava/lang/Math;->min(II)I

    move-result v5

    invoke-static {v5, v3}, Ljava/lang/Math;->min(II)I

    move-result v5

    sub-int v0, v4, v5

    const/16 v1, 0x18

    if-le v0, v1, :cond_1

    return v2

    :cond_1
    const/16 v0, 0xd8

    if-ge v4, v0, :cond_2

    const/16 v0, 0x2c

    if-le v5, v0, :cond_2

    return v2

    :cond_2
    const/4 v0, 0x1

    return v0
.end method

.method private static isBrightCardColor(I)Z
    .locals 6

    ushr-int/lit8 v0, p0, 0x18

    and-int/lit16 v0, v0, 0xff

    const/16 v1, 0xe0

    const/4 v2, 0x0

    if-ge v0, v1, :cond_0

    return v2

    :cond_0
    ushr-int/lit8 v0, p0, 0x10

    and-int/lit16 v0, v0, 0xff

    ushr-int/lit8 v1, p0, 0x8

    and-int/lit16 v1, v1, 0xff

    and-int/lit16 v3, p0, 0xff

    invoke-static {v0, v1}, Ljava/lang/Math;->max(II)I

    move-result v4

    invoke-static {v4, v3}, Ljava/lang/Math;->max(II)I

    move-result v4

    invoke-static {v0, v1}, Ljava/lang/Math;->min(II)I

    move-result v5

    invoke-static {v5, v3}, Ljava/lang/Math;->min(II)I

    move-result v5

    sub-int v0, v4, v5

    const/16 v1, 0x14

    if-le v0, v1, :cond_1

    return v2

    :cond_1
    const/16 v0, 0xf2

    if-ge v5, v0, :cond_2

    const/16 v0, 0x28

    if-le v4, v0, :cond_2

    return v2

    :cond_2
    const/4 v0, 0x1

    return v0
.end method

.method private static isClearableSurfaceDrawable(Landroid/view/View;Landroid/graphics/drawable/Drawable;)Z
    .locals 4

    const/4 v0, 0x0

    if-eqz p0, :cond_7

    if-nez p1, :cond_0

    goto :goto_1

    :cond_0
    instance-of v1, p1, Landroid/graphics/drawable/ColorDrawable;

    if-eqz v1, :cond_2

    check-cast p1, Landroid/graphics/drawable/ColorDrawable;

    invoke-virtual {p1}, Landroid/graphics/drawable/ColorDrawable;->getColor()I

    move-result v1

    if-nez v1, :cond_1

    return v0

    :cond_1
    invoke-static {v1}, Lcom/android/contacts/ContactsGlassHelper;->isOpaqueNeutralColor(I)Z

    move-result v0

    return v0

    :cond_2
    instance-of v1, p1, Landroid/graphics/drawable/GradientDrawable;

    if-eqz v1, :cond_4

    check-cast p1, Landroid/graphics/drawable/GradientDrawable;

    :try_start_0
    invoke-virtual {p1}, Landroid/graphics/drawable/GradientDrawable;->getCornerRadius()F

    move-result v1

    const/high16 v2, 0x3f800000    # 1.0f

    cmpl-float v1, v1, v2

    if-lez v1, :cond_3

    return v0

    :cond_3
    invoke-virtual {p1}, Landroid/graphics/drawable/GradientDrawable;->getCornerRadii()[F

    move-result-object v1

    if-nez v1, :cond_4

    invoke-virtual {p1}, Landroid/graphics/drawable/GradientDrawable;->getColor()Landroid/content/res/ColorStateList;

    move-result-object v1

    if-eqz v1, :cond_4

    invoke-virtual {v1}, Landroid/content/res/ColorStateList;->getDefaultColor()I

    move-result v1

    invoke-static {v1}, Lcom/android/contacts/ContactsGlassHelper;->isOpaqueNeutralColor(I)Z

    move-result v1
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    if-eqz v1, :cond_4

    const/4 v0, 0x1

    return v0

    :catch_0
    :cond_4
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v1

    invoke-virtual {v1}, Ljava/lang/Class;->getSimpleName()Ljava/lang/String;

    move-result-object v1

    const-string v2, "ActionBarOverlayLayout"

    invoke-virtual {v2, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_6

    const-string v2, "ActionBarContainer"

    invoke-virtual {v2, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_6

    const-string v2, "BottomNavigationView"

    invoke-virtual {v2, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_6

    const-string v2, "BottomNavigationMenuView"

    invoke-virtual {v2, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_5

    goto :goto_0

    :cond_5
    return v0

    :cond_6
    :goto_0
    const/4 v0, 0x1

    return v0

    :cond_7
    :goto_1
    return v0
.end method

.method private static isFrostedCardDrawable(Landroid/view/View;Landroid/graphics/drawable/Drawable;I)Z
    .locals 4

    const/4 v0, 0x0

    if-eqz p0, :cond_8

    if-nez p1, :cond_0

    goto :goto_2

    :cond_0
    invoke-virtual {p0}, Landroid/view/View;->getWidth()I

    move-result v1

    if-lez p2, :cond_1

    div-int/lit8 v2, p2, 0x2

    if-ge v1, v2, :cond_1

    return v0

    :cond_1
    instance-of v2, p0, Landroid/widget/Button;

    if-nez v2, :cond_8

    instance-of v2, p0, Landroid/widget/ImageView;

    if-eqz v2, :cond_2

    goto :goto_2

    :cond_2
    move-object v2, p1

    instance-of v3, p1, Landroid/graphics/drawable/StateListDrawable;

    if-eqz v3, :cond_3

    invoke-virtual {p1}, Landroid/graphics/drawable/Drawable;->getCurrent()Landroid/graphics/drawable/Drawable;

    move-result-object v2

    if-nez v2, :cond_3

    return v0

    :cond_3
    instance-of v3, v2, Landroid/graphics/drawable/GradientDrawable;

    if-eqz v3, :cond_6

    check-cast v2, Landroid/graphics/drawable/GradientDrawable;

    :try_start_0
    invoke-virtual {v2}, Landroid/graphics/drawable/GradientDrawable;->getCornerRadius()F

    move-result v1

    const/high16 v3, 0x3f800000    # 1.0f

    cmpl-float v1, v1, v3

    if-gtz v1, :cond_4

    invoke-virtual {v2}, Landroid/graphics/drawable/GradientDrawable;->getCornerRadii()[F

    move-result-object v1

    if-eqz v1, :cond_5

    :cond_4
    invoke-virtual {v2}, Landroid/graphics/drawable/GradientDrawable;->getColor()Landroid/content/res/ColorStateList;

    move-result-object v1

    if-eqz v1, :cond_5

    invoke-virtual {v1}, Landroid/content/res/ColorStateList;->getDefaultColor()I

    move-result v1

    invoke-static {v1}, Lcom/android/contacts/ContactsGlassHelper;->isBrightCardColor(I)Z

    move-result v1
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    if-eqz v1, :cond_5

    const/4 v0, 0x1

    return v0

    :catch_0
    :cond_5
    return v0

    :cond_6
    instance-of v2, v2, Landroid/graphics/drawable/NinePatchDrawable;

    if-eqz v2, :cond_8

    instance-of v2, p0, Landroid/view/ViewGroup;

    if-nez v2, :cond_7

    instance-of v2, p0, Landroid/widget/EditText;

    if-eqz v2, :cond_8

    :cond_7
    const/4 v0, 0x1

    return v0

    :cond_8
    :goto_2
    return v0
.end method

.method private static syncSurfaceTree(Landroid/view/View;ZII)V
    .locals 7

    if-nez p0, :cond_0

    return-void

    :cond_0
    const/16 v0, 0x14

    if-le p2, v0, :cond_1

    return-void

    :cond_1
    const-string v0, "ur_glass_bg_view"

    invoke-virtual {p0}, Landroid/view/View;->getTag()Ljava/lang/Object;

    move-result-object v1

    invoke-virtual {v0, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_2

    return-void

    :cond_2
    const v0, 0x200f001

    const v1, 0x200f003

    if-nez p1, :cond_4

    invoke-virtual {p0, v0}, Landroid/view/View;->getTag(I)Ljava/lang/Object;

    move-result-object v2

    instance-of v3, v2, Landroid/graphics/drawable/Drawable;

    const/4 v4, 0x0

    if-eqz v3, :cond_3

    check-cast v2, Landroid/graphics/drawable/Drawable;

    invoke-virtual {p0, v2}, Landroid/view/View;->setBackground(Landroid/graphics/drawable/Drawable;)V

    invoke-virtual {p0, v0, v4}, Landroid/view/View;->setTag(ILjava/lang/Object;)V

    :cond_3
    invoke-virtual {p0, v1}, Landroid/view/View;->getTag(I)Ljava/lang/Object;

    move-result-object v2

    if-eqz v2, :cond_9

    invoke-virtual {p0}, Landroid/view/View;->getBackground()Landroid/graphics/drawable/Drawable;

    move-result-object v2

    if-eqz v2, :cond_3a

    invoke-virtual {v2}, Landroid/graphics/drawable/Drawable;->mutate()Landroid/graphics/drawable/Drawable;

    move-result-object v2

    const/16 v3, 0xff

    invoke-virtual {v2, v3}, Landroid/graphics/drawable/Drawable;->setAlpha(I)V

    :cond_3a
    invoke-virtual {p0, v1, v4}, Landroid/view/View;->setTag(ILjava/lang/Object;)V

    goto :goto_1

    :cond_4
    if-lez p2, :cond_9

    invoke-virtual {p0}, Landroid/view/View;->getBackground()Landroid/graphics/drawable/Drawable;

    move-result-object v2

    if-eqz v2, :cond_9

    instance-of v3, p0, Landroid/view/ViewGroup;

    if-nez v3, :cond_5

    instance-of v4, p0, Landroid/widget/EditText;

    if-nez v4, :cond_5

    instance-of v4, p0, Landroid/widget/Button;

    if-nez v4, :cond_5

    instance-of v4, p0, Landroid/widget/ImageView;

    if-nez v4, :cond_5

    if-lez p3, :cond_5

    invoke-virtual {p0}, Landroid/view/View;->getWidth()I

    move-result v4

    mul-int/lit8 v5, p3, 0x2

    div-int/lit8 v5, v5, 0x3

    if-lt v4, v5, :cond_5

    const/4 v3, 0x1

    :cond_5
    if-eqz v3, :cond_7

    invoke-static {p0, v2}, Lcom/android/contacts/ContactsGlassHelper;->isClearableSurfaceDrawable(Landroid/view/View;Landroid/graphics/drawable/Drawable;)Z

    move-result v3

    if-eqz v3, :cond_7

    invoke-virtual {p0, v0}, Landroid/view/View;->getTag(I)Ljava/lang/Object;

    move-result-object v3

    if-nez v3, :cond_6

    invoke-virtual {p0, v0, v2}, Landroid/view/View;->setTag(ILjava/lang/Object;)V

    :cond_6
    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Landroid/view/View;->setBackgroundColor(I)V

    goto :goto_1

    :cond_7
    invoke-virtual {p0, v1}, Landroid/view/View;->getTag(I)Ljava/lang/Object;

    move-result-object v3

    if-nez v3, :cond_8

    invoke-static {p0, v2, p3}, Lcom/android/contacts/ContactsGlassHelper;->isFrostedCardDrawable(Landroid/view/View;Landroid/graphics/drawable/Drawable;I)Z

    move-result v3

    if-eqz v3, :cond_9

    sget-object v3, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    invoke-virtual {p0, v1, v3}, Landroid/view/View;->setTag(ILjava/lang/Object;)V

    :cond_8
    invoke-static {}, Lcom/android/contacts/ContactsGlassHelper;->getCardAlpha()I

    move-result v3

    invoke-virtual {v2}, Landroid/graphics/drawable/Drawable;->mutate()Landroid/graphics/drawable/Drawable;

    move-result-object v2

    invoke-virtual {v2, v3}, Landroid/graphics/drawable/Drawable;->setAlpha(I)V

    :cond_9
    :goto_1
    instance-of v0, p0, Landroid/view/ViewGroup;

    if-eqz v0, :cond_a

    check-cast p0, Landroid/view/ViewGroup;

    invoke-virtual {p0}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v0

    const/4 v1, 0x0

    add-int/lit8 v2, p2, 0x1

    :goto_2
    if-ge v1, v0, :cond_a

    invoke-virtual {p0, v1}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v3

    invoke-static {v3, p1, v2, p3}, Lcom/android/contacts/ContactsGlassHelper;->syncSurfaceTree(Landroid/view/View;ZII)V

    add-int/lit8 v1, v1, 0x1

    goto :goto_2

    :cond_a
    return-void
.end method

.method public static syncActivitySurfaces(Landroid/app/Activity;)V
    .locals 4

    if-nez p0, :cond_0

    return-void

    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/app/Activity;->isFinishing()Z

    move-result v0

    if-nez v0, :cond_3

    invoke-virtual {p0}, Landroid/app/Activity;->isDestroyed()Z

    move-result v0

    if-eqz v0, :cond_1

    goto :goto_0

    :cond_1
    invoke-virtual {p0}, Landroid/app/Activity;->getWindow()Landroid/view/Window;

    move-result-object v0

    if-eqz v0, :cond_3

    invoke-virtual {v0}, Landroid/view/Window;->isFloating()Z

    move-result v1

    if-eqz v1, :cond_2

    goto :goto_0

    :cond_2
    invoke-virtual {v0}, Landroid/view/Window;->getDecorView()Landroid/view/View;

    move-result-object v0

    if-eqz v0, :cond_3

    invoke-virtual {p0}, Landroid/app/Activity;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    invoke-virtual {v1}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v1

    iget v1, v1, Landroid/util/DisplayMetrics;->widthPixels:I

    sget-boolean v2, Lcom/android/contacts/ContactsGlassHelper;->sEnabled:Z

    const/4 v3, 0x0

    invoke-static {v0, v2, v3, v1}, Lcom/android/contacts/ContactsGlassHelper;->syncSurfaceTree(Landroid/view/View;ZII)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    :cond_3
    :goto_0
    return-void
.end method

.method public static applyToActivity(Landroid/app/Activity;)V
    .locals 10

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

    invoke-virtual {v2}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v3

    iget v9, v3, Landroid/util/DisplayMetrics;->widthPixels:I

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
    sget-boolean v5, Lcom/android/contacts/ContactsGlassHelper;->sEnabled:Z

    if-nez v5, :cond_8

    sget-object v5, Lcom/android/contacts/ContactsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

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

    invoke-static {v1}, Lcom/android/contacts/ContactsGlassHelper;->findBgView(Landroid/view/ViewGroup;)Landroid/widget/ImageView;

    move-result-object v5

    if-eqz v5, :cond_7

    const/16 v6, 0x8

    invoke-virtual {v5, v6}, Landroid/widget/ImageView;->setVisibility(I)V

    const/4 v6, 0x0

    invoke-virtual {v5, v6}, Landroid/widget/ImageView;->setRenderEffect(Landroid/graphics/RenderEffect;)V

    :cond_7
    invoke-static {v1, v4, v4, v9}, Lcom/android/contacts/ContactsGlassHelper;->syncSurfaceTree(Landroid/view/View;ZII)V

    new-instance v5, Landroid/graphics/drawable/ColorDrawable;

    invoke-direct {v5, v3}, Landroid/graphics/drawable/ColorDrawable;-><init>(I)V

    invoke-virtual {v0, v5}, Landroid/view/Window;->setBackgroundDrawable(Landroid/graphics/drawable/Drawable;)V

    invoke-virtual {v0, v3}, Landroid/view/Window;->setNavigationBarColor(I)V

    invoke-static {v1}, Lcom/android/contacts/ContactsGlassHelper;->invalidateTree(Landroid/view/View;)V

    return-void

    :cond_8
    sget-object v5, Lcom/android/contacts/ContactsGlassHelper;->sActivities:Ljava/util/WeakHashMap;

    sget-object v6, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    invoke-virtual {v5, p0, v6}, Ljava/util/WeakHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    sget v5, Lcom/android/contacts/ContactsGlassHelper;->sTransparency:I

    if-gez v5, :cond_9

    move v5, v4

    :cond_9
    const/16 v6, 0x64

    if-le v5, v6, :cond_a

    move v5, v6

    :cond_a
    rsub-int/lit8 v5, v5, 0x64

    invoke-static {p0}, Lcom/android/contacts/ContactsGlassHelper;->loadWallpaperBitmap(Landroid/content/Context;)Landroid/graphics/Bitmap;

    move-result-object v7

    invoke-static {v1}, Lcom/android/contacts/ContactsGlassHelper;->findBgView(Landroid/view/ViewGroup;)Landroid/widget/ImageView;

    move-result-object v8

    if-nez v8, :cond_b

    new-instance v8, Landroid/widget/ImageView;

    invoke-direct {v8, p0}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;)V

    const-string v3, "ur_glass_bg_view"

    invoke-virtual {v8, v3}, Landroid/widget/ImageView;->setTag(Ljava/lang/Object;)V

    sget-object v3, Landroid/widget/ImageView$ScaleType;->CENTER_CROP:Landroid/widget/ImageView$ScaleType;

    invoke-virtual {v8, v3}, Landroid/widget/ImageView;->setScaleType(Landroid/widget/ImageView$ScaleType;)V

    invoke-virtual {v8, v4}, Landroid/widget/ImageView;->setClickable(Z)V

    invoke-virtual {v8, v4}, Landroid/widget/ImageView;->setFocusable(Z)V

    const/4 v3, 0x2

    invoke-virtual {v8, v3}, Landroid/widget/ImageView;->setImportantForAccessibility(I)V

    new-instance v3, Landroid/widget/FrameLayout$LayoutParams;

    const/4 v6, -0x1

    invoke-direct {v3, v6, v6}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v1, v8, v4, v3}, Landroid/view/ViewGroup;->addView(Landroid/view/View;ILandroid/view/ViewGroup$LayoutParams;)V

    :cond_b
    if-eqz v7, :cond_c

    invoke-virtual {v8, v7}, Landroid/widget/ImageView;->setImageBitmap(Landroid/graphics/Bitmap;)V

    invoke-virtual {v8, v4}, Landroid/widget/ImageView;->setVisibility(I)V

    goto :goto_2

    :cond_c
    const/16 v3, 0x8

    invoke-virtual {v8, v3}, Landroid/widget/ImageView;->setVisibility(I)V

    :goto_2
    const/16 v6, 0x64

    mul-int/lit8 v3, v5, 0x41

    div-int/2addr v3, v6

    if-lez v3, :cond_d

    int-to-float v3, v3

    sget-object v7, Landroid/graphics/Shader$TileMode;->CLAMP:Landroid/graphics/Shader$TileMode;

    invoke-static {v3, v3, v7}, Landroid/graphics/RenderEffect;->createBlurEffect(FFLandroid/graphics/Shader$TileMode;)Landroid/graphics/RenderEffect;

    move-result-object v3

    invoke-virtual {v8, v3}, Landroid/widget/ImageView;->setRenderEffect(Landroid/graphics/RenderEffect;)V

    goto :goto_3

    :cond_d
    const/4 v3, 0x0

    invoke-virtual {v8, v3}, Landroid/widget/ImageView;->setRenderEffect(Landroid/graphics/RenderEffect;)V

    :goto_3
    if-eqz v2, :cond_e

    mul-int/lit16 v3, v5, 0x99

    div-int/2addr v3, v6

    shl-int/lit8 v3, v3, 0x18

    const v7, 0xa0a0e

    or-int/2addr v3, v7

    const/high16 v7, -0x1000000

    goto :goto_4

    :cond_e
    mul-int/lit16 v3, v5, 0x88

    div-int/2addr v3, v6

    shl-int/lit8 v3, v3, 0x18

    const v7, 0xf5f6fa

    or-int/2addr v3, v7

    const v7, -0x80809

    :goto_4
    new-instance v2, Landroid/graphics/drawable/ColorDrawable;

    invoke-direct {v2, v3}, Landroid/graphics/drawable/ColorDrawable;-><init>(I)V

    invoke-virtual {v8, v2}, Landroid/widget/ImageView;->setForeground(Landroid/graphics/drawable/Drawable;)V

    new-instance v3, Landroid/graphics/drawable/ColorDrawable;

    invoke-direct {v3, v7}, Landroid/graphics/drawable/ColorDrawable;-><init>(I)V

    invoke-virtual {v0, v3}, Landroid/view/Window;->setBackgroundDrawable(Landroid/graphics/drawable/Drawable;)V

    invoke-virtual {v0, v4}, Landroid/view/Window;->setNavigationBarColor(I)V

    invoke-virtual {v0, v4}, Landroid/view/Window;->setStatusBarColor(I)V

    const/4 v2, 0x1

    invoke-static {v1, v2, v4, v9}, Lcom/android/contacts/ContactsGlassHelper;->syncSurfaceTree(Landroid/view/View;ZII)V

    new-instance v2, Lcom/android/contacts/ContactsGlassHelper$3;

    invoke-direct {v2, p0}, Lcom/android/contacts/ContactsGlassHelper$3;-><init>(Landroid/app/Activity;)V

    invoke-virtual {v1, v2}, Landroid/view/ViewGroup;->post(Ljava/lang/Runnable;)Z

    const-wide/16 v5, 0xfa

    invoke-virtual {v1, v2, v5, v6}, Landroid/view/ViewGroup;->postDelayed(Ljava/lang/Runnable;J)Z

    const v2, 0x200f002

    invoke-virtual {v1, v2}, Landroid/view/ViewGroup;->getTag(I)Ljava/lang/Object;

    move-result-object v3

    if-nez v3, :cond_f

    sget-object v3, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    invoke-virtual {v1, v2, v3}, Landroid/view/ViewGroup;->setTag(ILjava/lang/Object;)V

    invoke-virtual {v1}, Landroid/view/ViewGroup;->getViewTreeObserver()Landroid/view/ViewTreeObserver;

    move-result-object v2

    if-eqz v2, :cond_f

    new-instance v3, Lcom/android/contacts/ContactsGlassHelper$4;

    invoke-direct {v3, p0}, Lcom/android/contacts/ContactsGlassHelper$4;-><init>(Landroid/app/Activity;)V

    invoke-virtual {v2, v3}, Landroid/view/ViewTreeObserver;->addOnGlobalLayoutListener(Landroid/view/ViewTreeObserver$OnGlobalLayoutListener;)V

    :cond_f
    invoke-static {v1}, Lcom/android/contacts/ContactsGlassHelper;->invalidateTree(Landroid/view/View;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    return-void
.end method

.method public static adjustCardColor(I)I
    .locals 4

    sget-boolean v0, Lcom/android/contacts/ContactsGlassHelper;->sEnabled:Z

    if-nez v0, :cond_0

    return p0

    :cond_0
    ushr-int/lit8 v0, p0, 0x18

    and-int/lit16 v0, v0, 0xff

    if-nez v0, :cond_1

    return p0

    :cond_1
    invoke-static {}, Lcom/android/contacts/ContactsGlassHelper;->getCardAlpha()I

    move-result v1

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

    invoke-static {v2}, Lcom/android/contacts/ContactsGlassHelper;->invalidateTree(Landroid/view/View;)V

    add-int/lit8 v1, v1, 0x1

    goto :goto_0

    :cond_1
    return-void
.end method
