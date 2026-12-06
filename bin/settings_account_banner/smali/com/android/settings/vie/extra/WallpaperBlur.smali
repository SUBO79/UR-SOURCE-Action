.class public Lcom/android/settings/vie/extra/WallpaperBlur;
.super Landroid/widget/ImageView;
.source "WallpaperBlur.java"


# annotations
.annotation system Ldalvik/annotation/MemberClasses;
    value = {
        Lcom/android/settings/vie/extra/WallpaperBlur$BlurObserver;
    }
.end annotation


# instance fields
.field private mObserver:Landroid/database/ContentObserver;

.field private mRegistered:Z


# direct methods
.method static bridge synthetic -$$Nest$mupdateBlur(Lcom/android/settings/vie/extra/WallpaperBlur;)V
    .registers 1

    invoke-direct {p0}, Lcom/android/settings/vie/extra/WallpaperBlur;->updateBlur()V

    return-void
.end method

.method public constructor <init>(Landroid/content/Context;)V
    .registers 3

    .line 36
    const/4 v0, 0x0

    invoke-direct {p0, p1, v0}, Lcom/android/settings/vie/extra/WallpaperBlur;-><init>(Landroid/content/Context;Landroid/util/AttributeSet;)V

    .line 37
    return-void
.end method

.method public constructor <init>(Landroid/content/Context;Landroid/util/AttributeSet;)V
    .registers 4

    .line 40
    invoke-direct {p0, p1, p2}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;Landroid/util/AttributeSet;)V

    .line 41
    new-instance p1, Lcom/android/settings/vie/extra/WallpaperBlur$BlurObserver;

    new-instance p2, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v0

    invoke-direct {p2, v0}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    invoke-direct {p1, p0, p2}, Lcom/android/settings/vie/extra/WallpaperBlur$BlurObserver;-><init>(Lcom/android/settings/vie/extra/WallpaperBlur;Landroid/os/Handler;)V

    iput-object p1, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mObserver:Landroid/database/ContentObserver;

    .line 42
    invoke-direct {p0}, Lcom/android/settings/vie/extra/WallpaperBlur;->updateBlur()V

    .line 43
    return-void
.end method

.method private updateBlur()V
    .registers 4

    .line 74
    :try_start_0
    invoke-virtual {p0}, Lcom/android/settings/vie/extra/WallpaperBlur;->getContext()Landroid/content/Context;

    move-result-object v0

    .line 75
    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    const-string v1, "vie_blur"

    const/16 v2, 0xc

    invoke-static {v0, v1, v2}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v0

    .line 76
    if-lez v0, :cond_1d

    .line 77
    int-to-float v0, v0

    .line 78
    sget-object v1, Landroid/graphics/Shader$TileMode;->CLAMP:Landroid/graphics/Shader$TileMode;

    invoke-static {v0, v0, v1}, Landroid/graphics/RenderEffect;->createBlurEffect(FFLandroid/graphics/Shader$TileMode;)Landroid/graphics/RenderEffect;

    move-result-object v0

    invoke-virtual {p0, v0}, Lcom/android/settings/vie/extra/WallpaperBlur;->setRenderEffect(Landroid/graphics/RenderEffect;)V

    .line 79
    goto :goto_22

    :cond_1d
    nop

    .line 80
    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Lcom/android/settings/vie/extra/WallpaperBlur;->setRenderEffect(Landroid/graphics/RenderEffect;)V
    :try_end_22
    .catchall {:try_start_0 .. :try_end_22} :catchall_23

    .line 83
    :goto_22
    goto :goto_24

    .line 82
    :catchall_23
    move-exception v0

    .line 85
    :goto_24
    :try_start_24
    invoke-virtual {p0}, Lcom/android/settings/vie/extra/WallpaperBlur;->getContext()Landroid/content/Context;

    move-result-object v0

    invoke-static {v0}, Landroid/app/WallpaperManager;->getInstance(Landroid/content/Context;)Landroid/app/WallpaperManager;

    move-result-object v0

    invoke-virtual {v0}, Landroid/app/WallpaperManager;->getDrawable()Landroid/graphics/drawable/Drawable;

    move-result-object v0

    .line 86
    if-eqz v0, :cond_35

    .line 87
    invoke-virtual {p0, v0}, Lcom/android/settings/vie/extra/WallpaperBlur;->setImageDrawable(Landroid/graphics/drawable/Drawable;)V
    :try_end_35
    .catchall {:try_start_24 .. :try_end_35} :catchall_36

    .line 90
    :cond_35
    goto :goto_37

    .line 89
    :catchall_36
    move-exception v0

    .line 91
    :goto_37
    return-void
.end method


# virtual methods
.method protected onAttachedToWindow()V
    .registers 5

    .line 47
    invoke-super {p0}, Landroid/widget/ImageView;->onAttachedToWindow()V

    .line 48
    iget-boolean v0, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mRegistered:Z

    if-nez v0, :cond_2f

    iget-object v0, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mObserver:Landroid/database/ContentObserver;

    if-eqz v0, :cond_2f

    .line 50
    :try_start_b
    invoke-virtual {p0}, Lcom/android/settings/vie/extra/WallpaperBlur;->getContext()Landroid/content/Context;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    .line 51
    const-string v1, "_blur_radius"

    invoke-static {v1}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v1

    iget-object v2, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mObserver:Landroid/database/ContentObserver;

    const/4 v3, 0x0

    invoke-virtual {v0, v1, v3, v2}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    .line 52
    const-string v1, "vie_blur"

    invoke-static {v1}, Landroid/provider/Settings$System;->getUriFor(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v1

    iget-object v2, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mObserver:Landroid/database/ContentObserver;

    invoke-virtual {v0, v1, v3, v2}, Landroid/content/ContentResolver;->registerContentObserver(Landroid/net/Uri;ZLandroid/database/ContentObserver;)V

    .line 53
    const/4 v0, 0x1

    iput-boolean v0, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mRegistered:Z
    :try_end_2d
    .catchall {:try_start_b .. :try_end_2d} :catchall_2e

    .line 55
    goto :goto_2f

    .line 54
    :catchall_2e
    move-exception v0

    .line 57
    :cond_2f
    :goto_2f
    invoke-direct {p0}, Lcom/android/settings/vie/extra/WallpaperBlur;->updateBlur()V

    .line 58
    return-void
.end method

.method protected onDetachedFromWindow()V
    .registers 3

    .line 62
    iget-boolean v0, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mRegistered:Z

    if-eqz v0, :cond_1a

    iget-object v0, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mObserver:Landroid/database/ContentObserver;

    if-eqz v0, :cond_1a

    .line 64
    :try_start_8
    invoke-virtual {p0}, Lcom/android/settings/vie/extra/WallpaperBlur;->getContext()Landroid/content/Context;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    iget-object v1, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mObserver:Landroid/database/ContentObserver;

    invoke-virtual {v0, v1}, Landroid/content/ContentResolver;->unregisterContentObserver(Landroid/database/ContentObserver;)V
    :try_end_15
    .catchall {:try_start_8 .. :try_end_15} :catchall_16

    .line 66
    goto :goto_17

    .line 65
    :catchall_16
    move-exception v0

    .line 67
    :goto_17
    const/4 v0, 0x0

    iput-boolean v0, p0, Lcom/android/settings/vie/extra/WallpaperBlur;->mRegistered:Z

    .line 69
    :cond_1a
    invoke-super {p0}, Landroid/widget/ImageView;->onDetachedFromWindow()V

    .line 70
    return-void
.end method
