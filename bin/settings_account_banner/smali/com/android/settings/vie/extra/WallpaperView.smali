.class public Lcom/android/settings/vie/extra/WallpaperView;
.super Landroid/widget/ImageView;
.source "WallpaperView.java"


# instance fields
.field private final context:Landroid/content/Context;


# direct methods
.method public constructor <init>(Landroid/content/Context;)V
    .registers 2

    .line 13
    invoke-direct {p0, p1}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;)V

    .line 14
    iput-object p1, p0, Lcom/android/settings/vie/extra/WallpaperView;->context:Landroid/content/Context;

    .line 15
    return-void
.end method

.method public constructor <init>(Landroid/content/Context;Landroid/util/AttributeSet;)V
    .registers 3

    .line 18
    invoke-direct {p0, p1, p2}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;Landroid/util/AttributeSet;)V

    .line 19
    iput-object p1, p0, Lcom/android/settings/vie/extra/WallpaperView;->context:Landroid/content/Context;

    .line 20
    return-void
.end method

.method public constructor <init>(Landroid/content/Context;Landroid/util/AttributeSet;I)V
    .registers 4

    .line 23
    invoke-direct {p0, p1, p2, p3}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;Landroid/util/AttributeSet;I)V

    .line 24
    iput-object p1, p0, Lcom/android/settings/vie/extra/WallpaperView;->context:Landroid/content/Context;

    .line 25
    return-void
.end method

.method private loadWallpaper()V
    .registers 2

    .line 41
    :try_start_0
    iget-object v0, p0, Lcom/android/settings/vie/extra/WallpaperView;->context:Landroid/content/Context;

    invoke-static {v0}, Landroid/app/WallpaperManager;->getInstance(Landroid/content/Context;)Landroid/app/WallpaperManager;

    move-result-object v0

    invoke-virtual {v0}, Landroid/app/WallpaperManager;->getDrawable()Landroid/graphics/drawable/Drawable;

    move-result-object v0

    .line 42
    if-eqz v0, :cond_f

    .line 43
    invoke-virtual {p0, v0}, Lcom/android/settings/vie/extra/WallpaperView;->setImageDrawable(Landroid/graphics/drawable/Drawable;)V
    :try_end_f
    .catchall {:try_start_0 .. :try_end_f} :catchall_10

    .line 46
    :cond_f
    goto :goto_11

    .line 45
    :catchall_10
    move-exception v0

    .line 47
    :goto_11
    return-void
.end method


# virtual methods
.method protected onAttachedToWindow()V
    .registers 1

    .line 29
    invoke-super {p0}, Landroid/widget/ImageView;->onAttachedToWindow()V

    .line 30
    invoke-direct {p0}, Lcom/android/settings/vie/extra/WallpaperView;->loadWallpaper()V

    .line 31
    return-void
.end method

.method protected onSizeChanged(IIII)V
    .registers 5

    .line 35
    invoke-super {p0, p1, p2, p3, p4}, Landroid/widget/ImageView;->onSizeChanged(IIII)V

    .line 36
    invoke-direct {p0}, Lcom/android/settings/vie/extra/WallpaperView;->loadWallpaper()V

    .line 37
    return-void
.end method
