.class public Lcom/android/settings/device/UrHeroBgView;
.super Landroid/widget/FrameLayout;
.source "UrHeroBgView.java"

# interfaces
.implements Landroid/view/TextureView$SurfaceTextureListener;


# annotations
.annotation system Ldalvik/annotation/MemberClasses;
    value = {
        Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;
    }
.end annotation


# static fields
.field private static final ASSET_LAST_FRAME:Ljava/lang/String; = "ur_hero_last_frame.webp"

.field private static final ASSET_POSTER:Ljava/lang/String; = "ur_hero_first_frame.webp"

.field private static final ASSET_VIDEO:Ljava/lang/String; = "ur_hero_bg.mp4"


# instance fields
.field private heroContainer:Landroid/widget/FrameLayout;

.field private isDarkMode:Z

.field private isWindowVisible:Z

.field private lastFrameBitmap:Landroid/graphics/Bitmap;

.field private mediaPlayer:Landroid/media/MediaPlayer;

.field private playbackCompleted:Z

.field private posterView:Landroid/widget/ImageView;

.field private scrimView:Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;

.field private textureView:Landroid/view/TextureView;

.field private tintLayer:Landroid/view/View;

.field private videoFadedIn:Z

.field private videoHeight:I

.field private videoSurface:Landroid/view/Surface;

.field private videoWidth:I


# direct methods
.method static bridge synthetic -$$Nest$fgetisWindowVisible(Lcom/android/settings/device/UrHeroBgView;)Z
    .registers 1

    iget-boolean p0, p0, Lcom/android/settings/device/UrHeroBgView;->isWindowVisible:Z

    return p0
.end method

.method static bridge synthetic -$$Nest$fgetlastFrameBitmap(Lcom/android/settings/device/UrHeroBgView;)Landroid/graphics/Bitmap;
    .registers 1

    iget-object p0, p0, Lcom/android/settings/device/UrHeroBgView;->lastFrameBitmap:Landroid/graphics/Bitmap;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fgetposterView(Lcom/android/settings/device/UrHeroBgView;)Landroid/widget/ImageView;
    .registers 1

    iget-object p0, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fgettextureView(Lcom/android/settings/device/UrHeroBgView;)Landroid/view/TextureView;
    .registers 1

    iget-object p0, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fputplaybackCompleted(Lcom/android/settings/device/UrHeroBgView;Z)V
    .registers 2

    iput-boolean p1, p0, Lcom/android/settings/device/UrHeroBgView;->playbackCompleted:Z

    return-void
.end method

.method static bridge synthetic -$$Nest$fputvideoHeight(Lcom/android/settings/device/UrHeroBgView;I)V
    .registers 2

    iput p1, p0, Lcom/android/settings/device/UrHeroBgView;->videoHeight:I

    return-void
.end method

.method static bridge synthetic -$$Nest$fputvideoWidth(Lcom/android/settings/device/UrHeroBgView;I)V
    .registers 2

    iput p1, p0, Lcom/android/settings/device/UrHeroBgView;->videoWidth:I

    return-void
.end method

.method static bridge synthetic -$$Nest$mfadeInVideo(Lcom/android/settings/device/UrHeroBgView;)V
    .registers 1

    invoke-direct {p0}, Lcom/android/settings/device/UrHeroBgView;->fadeInVideo()V

    return-void
.end method

.method static bridge synthetic -$$Nest$mreleaseMediaPlayer(Lcom/android/settings/device/UrHeroBgView;)V
    .registers 1

    invoke-direct {p0}, Lcom/android/settings/device/UrHeroBgView;->releaseMediaPlayer()V

    return-void
.end method

.method static bridge synthetic -$$Nest$mupdateCenterCropMatrix(Lcom/android/settings/device/UrHeroBgView;II)V
    .registers 3

    invoke-direct {p0, p1, p2}, Lcom/android/settings/device/UrHeroBgView;->updateCenterCropMatrix(II)V

    return-void
.end method

.method public constructor <init>(Landroid/content/Context;)V
    .registers 3

    .line 58
    invoke-direct {p0, p1}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;)V

    .line 53
    const/4 v0, 0x1

    iput-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView;->isWindowVisible:Z

    .line 59
    invoke-direct {p0, p1}, Lcom/android/settings/device/UrHeroBgView;->init(Landroid/content/Context;)V

    .line 60
    return-void
.end method

.method public constructor <init>(Landroid/content/Context;Landroid/util/AttributeSet;)V
    .registers 3

    .line 63
    invoke-direct {p0, p1, p2}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;Landroid/util/AttributeSet;)V

    .line 53
    const/4 p2, 0x1

    iput-boolean p2, p0, Lcom/android/settings/device/UrHeroBgView;->isWindowVisible:Z

    .line 64
    invoke-direct {p0, p1}, Lcom/android/settings/device/UrHeroBgView;->init(Landroid/content/Context;)V

    .line 65
    return-void
.end method

.method public constructor <init>(Landroid/content/Context;Landroid/util/AttributeSet;I)V
    .registers 4

    .line 68
    invoke-direct {p0, p1, p2, p3}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;Landroid/util/AttributeSet;I)V

    .line 53
    const/4 p2, 0x1

    iput-boolean p2, p0, Lcom/android/settings/device/UrHeroBgView;->isWindowVisible:Z

    .line 69
    invoke-direct {p0, p1}, Lcom/android/settings/device/UrHeroBgView;->init(Landroid/content/Context;)V

    .line 70
    return-void
.end method

.method public constructor <init>(Landroid/content/Context;Landroid/util/AttributeSet;II)V
    .registers 5

    .line 73
    invoke-direct {p0, p1, p2, p3, p4}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;Landroid/util/AttributeSet;II)V

    .line 53
    const/4 p2, 0x1

    iput-boolean p2, p0, Lcom/android/settings/device/UrHeroBgView;->isWindowVisible:Z

    .line 74
    invoke-direct {p0, p1}, Lcom/android/settings/device/UrHeroBgView;->init(Landroid/content/Context;)V

    .line 75
    return-void
.end method

.method private applyThemeColors()V
    .registers 6

    .line 137
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getConfiguration()Landroid/content/res/Configuration;

    move-result-object v0

    invoke-direct {p0, v0}, Lcom/android/settings/device/UrHeroBgView;->detectDarkMode(Landroid/content/res/Configuration;)Z

    move-result v0

    iput-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView;->isDarkMode:Z

    .line 138
    iget-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView;->isDarkMode:Z

    invoke-direct {p0, v0}, Lcom/android/settings/device/UrHeroBgView;->resolvePageBackgroundColor(Z)I

    move-result v0

    .line 139
    invoke-virtual {p0, v0}, Lcom/android/settings/device/UrHeroBgView;->setBackgroundColor(I)V

    .line 141
    iget-boolean v1, p0, Lcom/android/settings/device/UrHeroBgView;->isDarkMode:Z

    const v2, 0x3f3851ec    # 0.72f

    const/16 v3, 0x14

    if-eqz v1, :cond_53

    .line 143
    new-instance v1, Landroid/graphics/ColorMatrix;

    new-array v3, v3, [F

    fill-array-data v3, :array_a6

    invoke-direct {v1, v3}, Landroid/graphics/ColorMatrix;-><init>([F)V

    .line 149
    iget-object v3, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    new-instance v4, Landroid/graphics/ColorMatrixColorFilter;

    invoke-direct {v4, v1}, Landroid/graphics/ColorMatrixColorFilter;-><init>(Landroid/graphics/ColorMatrix;)V

    invoke-virtual {v3, v4}, Landroid/widget/ImageView;->setColorFilter(Landroid/graphics/ColorFilter;)V

    .line 150
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    const v3, 0x3f6b851f    # 0.92f

    invoke-virtual {v1, v3}, Landroid/widget/ImageView;->setAlpha(F)V

    .line 151
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->tintLayer:Landroid/view/View;

    const-string v3, "#3E29125A"

    invoke-static {v3}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v3

    invoke-virtual {v1, v3}, Landroid/view/View;->setBackgroundColor(I)V

    .line 152
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    const-string v3, "#FF0A0614"

    invoke-static {v3}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v3

    invoke-virtual {v1, v3}, Landroid/widget/FrameLayout;->setBackgroundColor(I)V

    .line 153
    goto :goto_82

    .line 155
    :cond_53
    new-instance v1, Landroid/graphics/ColorMatrix;

    new-array v3, v3, [F

    fill-array-data v3, :array_d2

    invoke-direct {v1, v3}, Landroid/graphics/ColorMatrix;-><init>([F)V

    .line 161
    iget-object v3, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    new-instance v4, Landroid/graphics/ColorMatrixColorFilter;

    invoke-direct {v4, v1}, Landroid/graphics/ColorMatrixColorFilter;-><init>(Landroid/graphics/ColorMatrix;)V

    invoke-virtual {v3, v4}, Landroid/widget/ImageView;->setColorFilter(Landroid/graphics/ColorFilter;)V

    .line 162
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    invoke-virtual {v1, v2}, Landroid/widget/ImageView;->setAlpha(F)V

    .line 163
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->tintLayer:Landroid/view/View;

    const-string v3, "#38CFE3FF"

    invoke-static {v3}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v3

    invoke-virtual {v1, v3}, Landroid/view/View;->setBackgroundColor(I)V

    .line 164
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    const-string v3, "#FFEAF3FF"

    invoke-static {v3}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result v3

    invoke-virtual {v1, v3}, Landroid/widget/FrameLayout;->setBackgroundColor(I)V

    .line 167
    :goto_82
    iget-boolean v1, p0, Lcom/android/settings/device/UrHeroBgView;->videoFadedIn:Z

    if-eqz v1, :cond_9a

    iget-boolean v1, p0, Lcom/android/settings/device/UrHeroBgView;->playbackCompleted:Z

    if-nez v1, :cond_9a

    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    if-eqz v1, :cond_9a

    .line 168
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    iget-boolean v3, p0, Lcom/android/settings/device/UrHeroBgView;->isDarkMode:Z

    if-eqz v3, :cond_97

    const v2, 0x3f70a3d7    # 0.94f

    :cond_97
    invoke-virtual {v1, v2}, Landroid/view/TextureView;->setAlpha(F)V

    .line 171
    :cond_9a
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->scrimView:Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;

    if-eqz v1, :cond_a5

    .line 172
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->scrimView:Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;

    iget-boolean v2, p0, Lcom/android/settings/device/UrHeroBgView;->isDarkMode:Z

    invoke-virtual {v1, v2, v0}, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;->updatePalette(ZI)V

    .line 174
    :cond_a5
    return-void

    :array_a6
    .array-data 4
        0x3f47ae14    # 0.78f
        0x3d4ccccd    # 0.05f
        0x3e0f5c29    # 0.14f
        0x0
        0x41400000    # 12.0f
        0x3d23d70a    # 0.04f
        0x3f1eb852    # 0.62f
        0x3dcccccd    # 0.1f
        0x0
        0x40c00000    # 6.0f
        0x3e3851ec    # 0.18f
        0x3da3d70a    # 0.08f
        0x3f933333    # 1.15f
        0x0
        0x41e00000    # 28.0f
        0x0
        0x0
        0x0
        0x3f800000    # 1.0f
        0x0
    .end array-data

    :array_d2
    .array-data 4
        0x3f1eb852    # 0.62f
        0x3d4ccccd    # 0.05f
        0x3d23d70a    # 0.04f
        0x0
        0x42b00000    # 88.0f
        0x3d75c28f    # 0.06f
        0x3f47ae14    # 0.78f
        0x3da3d70a    # 0.08f
        0x0
        0x42c40000    # 98.0f
        0x3d75c28f    # 0.06f
        0x3dcccccd    # 0.1f
        0x3f70a3d7    # 0.94f
        0x0
        0x42d80000    # 108.0f
        0x0
        0x0
        0x0
        0x3f800000    # 1.0f
        0x0
    .end array-data
.end method

.method private detectDarkMode(Landroid/content/res/Configuration;)Z
    .registers 4

    .line 126
    const/4 v0, 0x0

    if-nez p1, :cond_4

    .line 127
    return v0

    .line 129
    :cond_4
    iget p1, p1, Landroid/content/res/Configuration;->uiMode:I

    and-int/lit8 p1, p1, 0x30

    const/16 v1, 0x20

    if-ne p1, v1, :cond_d

    const/4 v0, 0x1

    :cond_d
    return v0
.end method

.method private fadeInVideo()V
    .registers 4

    .line 318
    iget-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView;->videoFadedIn:Z

    if-nez v0, :cond_2f

    iget-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView;->playbackCompleted:Z

    if-nez v0, :cond_2f

    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    if-nez v0, :cond_d

    goto :goto_2f

    .line 321
    :cond_d
    const/4 v0, 0x1

    iput-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView;->videoFadedIn:Z

    .line 322
    iget-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView;->isDarkMode:Z

    if-eqz v0, :cond_18

    const v0, 0x3f70a3d7    # 0.94f

    goto :goto_1b

    :cond_18
    const v0, 0x3f3851ec    # 0.72f

    .line 323
    :goto_1b
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    invoke-virtual {v1}, Landroid/view/TextureView;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object v1

    invoke-virtual {v1, v0}, Landroid/view/ViewPropertyAnimator;->alpha(F)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    const-wide/16 v1, 0x118

    invoke-virtual {v0, v1, v2}, Landroid/view/ViewPropertyAnimator;->setDuration(J)Landroid/view/ViewPropertyAnimator;

    move-result-object v0

    invoke-virtual {v0}, Landroid/view/ViewPropertyAnimator;->start()V

    .line 324
    return-void

    .line 319
    :cond_2f
    :goto_2f
    return-void
.end method

.method private init(Landroid/content/Context;)V
    .registers 6

    .line 78
    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Lcom/android/settings/device/UrHeroBgView;->setClipChildren(Z)V

    .line 79
    invoke-virtual {p0, v0}, Lcom/android/settings/device/UrHeroBgView;->setClipToPadding(Z)V

    .line 81
    new-instance v0, Landroid/widget/FrameLayout;

    invoke-direct {v0, p1}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;)V

    iput-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    .line 82
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    new-instance v1, Landroid/widget/FrameLayout$LayoutParams;

    const/16 v2, 0x30

    const/4 v3, -0x1

    invoke-direct {v1, v3, v3, v2}, Landroid/widget/FrameLayout$LayoutParams;-><init>(III)V

    invoke-virtual {p0, v0, v1}, Lcom/android/settings/device/UrHeroBgView;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 84
    new-instance v0, Landroid/widget/ImageView;

    invoke-direct {v0, p1}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;)V

    iput-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    .line 85
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    sget-object v1, Landroid/widget/ImageView$ScaleType;->CENTER_CROP:Landroid/widget/ImageView$ScaleType;

    invoke-virtual {v0, v1}, Landroid/widget/ImageView;->setScaleType(Landroid/widget/ImageView$ScaleType;)V

    .line 86
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    const v1, 0x3f6b851f    # 0.92f

    invoke-virtual {v0, v1}, Landroid/widget/ImageView;->setAlpha(F)V

    .line 87
    const-string v0, "ur_hero_first_frame.webp"

    invoke-direct {p0, p1, v0}, Lcom/android/settings/device/UrHeroBgView;->loadAssetBitmap(Landroid/content/Context;Ljava/lang/String;)Landroid/graphics/Bitmap;

    move-result-object v0

    .line 88
    if-eqz v0, :cond_3e

    .line 89
    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    invoke-virtual {v1, v0}, Landroid/widget/ImageView;->setImageBitmap(Landroid/graphics/Bitmap;)V

    .line 91
    :cond_3e
    const-string v0, "ur_hero_last_frame.webp"

    invoke-direct {p0, p1, v0}, Lcom/android/settings/device/UrHeroBgView;->loadAssetBitmap(Landroid/content/Context;Ljava/lang/String;)Landroid/graphics/Bitmap;

    move-result-object v0

    iput-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->lastFrameBitmap:Landroid/graphics/Bitmap;

    .line 92
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->posterView:Landroid/widget/ImageView;

    new-instance v2, Landroid/widget/FrameLayout$LayoutParams;

    invoke-direct {v2, v3, v3}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v0, v1, v2}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 94
    new-instance v0, Landroid/view/TextureView;

    invoke-direct {v0, p1}, Landroid/view/TextureView;-><init>(Landroid/content/Context;)V

    iput-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    .line 95
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    const/4 v1, 0x0

    invoke-virtual {v0, v1}, Landroid/view/TextureView;->setAlpha(F)V

    .line 96
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    invoke-virtual {v0, p0}, Landroid/view/TextureView;->setSurfaceTextureListener(Landroid/view/TextureView$SurfaceTextureListener;)V

    .line 97
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    new-instance v2, Landroid/widget/FrameLayout$LayoutParams;

    invoke-direct {v2, v3, v3}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v0, v1, v2}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 99
    new-instance v0, Landroid/view/View;

    invoke-direct {v0, p1}, Landroid/view/View;-><init>(Landroid/content/Context;)V

    iput-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->tintLayer:Landroid/view/View;

    .line 100
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    iget-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->tintLayer:Landroid/view/View;

    new-instance v2, Landroid/widget/FrameLayout$LayoutParams;

    invoke-direct {v2, v3, v3}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v0, v1, v2}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 102
    new-instance v0, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;

    invoke-direct {v0, p1}, Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;-><init>(Landroid/content/Context;)V

    iput-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->scrimView:Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;

    .line 103
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->scrimView:Lcom/android/settings/device/UrHeroBgView$ScrimOverlayView;

    new-instance v1, Landroid/widget/FrameLayout$LayoutParams;

    invoke-direct {v1, v3, v3}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {p1, v0, v1}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    .line 105
    invoke-direct {p0}, Lcom/android/settings/device/UrHeroBgView;->applyThemeColors()V

    .line 106
    return-void
.end method

.method private loadAssetBitmap(Landroid/content/Context;Ljava/lang/String;)Landroid/graphics/Bitmap;
    .registers 4

    .line 109
    nop

    .line 111
    const/4 v0, 0x0

    :try_start_2
    invoke-virtual {p1}, Landroid/content/Context;->getAssets()Landroid/content/res/AssetManager;

    move-result-object p1

    invoke-virtual {p1, p2}, Landroid/content/res/AssetManager;->open(Ljava/lang/String;)Ljava/io/InputStream;

    move-result-object p1
    :try_end_a
    .catchall {:try_start_2 .. :try_end_a} :catchall_18

    .line 112
    :try_start_a
    invoke-static {p1}, Landroid/graphics/BitmapFactory;->decodeStream(Ljava/io/InputStream;)Landroid/graphics/Bitmap;

    move-result-object p2
    :try_end_e
    .catchall {:try_start_a .. :try_end_e} :catchall_16

    .line 116
    if-eqz p1, :cond_15

    .line 118
    :try_start_10
    invoke-virtual {p1}, Ljava/io/InputStream;->close()V
    :try_end_13
    .catchall {:try_start_10 .. :try_end_13} :catchall_14

    .line 120
    goto :goto_15

    .line 119
    :catchall_14
    move-exception p1

    .line 112
    :cond_15
    :goto_15
    return-object p2

    .line 113
    :catchall_16
    move-exception p2

    goto :goto_1a

    :catchall_18
    move-exception p1

    move-object p1, v0

    .line 114
    :goto_1a
    nop

    .line 116
    if-eqz p1, :cond_22

    .line 118
    :try_start_1d
    invoke-virtual {p1}, Ljava/io/InputStream;->close()V
    :try_end_20
    .catchall {:try_start_1d .. :try_end_20} :catchall_21

    .line 120
    goto :goto_22

    .line 119
    :catchall_21
    move-exception p1

    .line 114
    :cond_22
    :goto_22
    return-object v0
.end method

.method private releaseMediaPlayer()V
    .registers 4

    .line 343
    const/4 v0, 0x0

    iput-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView;->videoFadedIn:Z

    .line 344
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->mediaPlayer:Landroid/media/MediaPlayer;

    .line 345
    const/4 v1, 0x0

    iput-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->mediaPlayer:Landroid/media/MediaPlayer;

    .line 346
    if-eqz v0, :cond_19

    .line 348
    :try_start_a
    invoke-virtual {v0, v1}, Landroid/media/MediaPlayer;->setSurface(Landroid/view/Surface;)V
    :try_end_d
    .catchall {:try_start_a .. :try_end_d} :catchall_e

    .line 350
    goto :goto_f

    .line 349
    :catchall_e
    move-exception v2

    .line 352
    :goto_f
    :try_start_f
    invoke-virtual {v0}, Landroid/media/MediaPlayer;->reset()V
    :try_end_12
    .catchall {:try_start_f .. :try_end_12} :catchall_13

    .line 354
    goto :goto_14

    .line 353
    :catchall_13
    move-exception v2

    .line 356
    :goto_14
    :try_start_14
    invoke-virtual {v0}, Landroid/media/MediaPlayer;->release()V
    :try_end_17
    .catchall {:try_start_14 .. :try_end_17} :catchall_18

    .line 358
    goto :goto_19

    .line 357
    :catchall_18
    move-exception v0

    .line 360
    :cond_19
    :goto_19
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->videoSurface:Landroid/view/Surface;

    .line 361
    iput-object v1, p0, Lcom/android/settings/device/UrHeroBgView;->videoSurface:Landroid/view/Surface;

    .line 362
    if-eqz v0, :cond_24

    .line 364
    :try_start_1f
    invoke-virtual {v0}, Landroid/view/Surface;->release()V
    :try_end_22
    .catchall {:try_start_1f .. :try_end_22} :catchall_23

    .line 366
    goto :goto_24

    .line 365
    :catchall_23
    move-exception v0

    .line 368
    :cond_24
    :goto_24
    return-void
.end method

.method private resolvePageBackgroundColor(Z)I
    .registers 2

    .line 133
    if-eqz p1, :cond_5

    const-string p1, "#FF000000"

    goto :goto_7

    :cond_5
    const-string p1, "#FFF5F5F5"

    :goto_7
    invoke-static {p1}, Landroid/graphics/Color;->parseColor(Ljava/lang/String;)I

    move-result p1

    return p1
.end method

.method private startVideo(Landroid/graphics/SurfaceTexture;)V
    .registers 10

    .line 226
    invoke-direct {p0}, Lcom/android/settings/device/UrHeroBgView;->releaseMediaPlayer()V

    .line 227
    nop

    .line 229
    const/4 v1, 0x0

    :try_start_5
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView;->getContext()Landroid/content/Context;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/Context;->getAssets()Landroid/content/res/AssetManager;

    move-result-object v0

    const-string v2, "ur_hero_bg.mp4"

    invoke-virtual {v0, v2}, Landroid/content/res/AssetManager;->openFd(Ljava/lang/String;)Landroid/content/res/AssetFileDescriptor;

    move-result-object v1

    .line 230
    new-instance v0, Landroid/view/Surface;

    invoke-direct {v0, p1}, Landroid/view/Surface;-><init>(Landroid/graphics/SurfaceTexture;)V

    iput-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->videoSurface:Landroid/view/Surface;

    .line 231
    new-instance v2, Landroid/media/MediaPlayer;

    invoke-direct {v2}, Landroid/media/MediaPlayer;-><init>()V

    .line 232
    new-instance p1, Landroid/media/AudioAttributes$Builder;

    invoke-direct {p1}, Landroid/media/AudioAttributes$Builder;-><init>()V

    .line 233
    const/16 v0, 0xd

    invoke-virtual {p1, v0}, Landroid/media/AudioAttributes$Builder;->setUsage(I)Landroid/media/AudioAttributes$Builder;

    move-result-object p1

    .line 234
    const/4 v0, 0x3

    invoke-virtual {p1, v0}, Landroid/media/AudioAttributes$Builder;->setContentType(I)Landroid/media/AudioAttributes$Builder;

    move-result-object p1

    .line 235
    invoke-virtual {p1}, Landroid/media/AudioAttributes$Builder;->build()Landroid/media/AudioAttributes;

    move-result-object p1

    .line 232
    invoke-virtual {v2, p1}, Landroid/media/MediaPlayer;->setAudioAttributes(Landroid/media/AudioAttributes;)V

    .line 236
    invoke-virtual {v1}, Landroid/content/res/AssetFileDescriptor;->getFileDescriptor()Ljava/io/FileDescriptor;

    move-result-object v3

    invoke-virtual {v1}, Landroid/content/res/AssetFileDescriptor;->getStartOffset()J

    move-result-wide v4

    invoke-virtual {v1}, Landroid/content/res/AssetFileDescriptor;->getLength()J

    move-result-wide v6

    invoke-virtual/range {v2 .. v7}, Landroid/media/MediaPlayer;->setDataSource(Ljava/io/FileDescriptor;JJ)V

    .line 237
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView;->videoSurface:Landroid/view/Surface;

    invoke-virtual {v2, p1}, Landroid/media/MediaPlayer;->setSurface(Landroid/view/Surface;)V

    .line 238
    const/4 p1, 0x0

    invoke-virtual {v2, p1}, Landroid/media/MediaPlayer;->setLooping(Z)V

    .line 239
    const/4 p1, 0x0

    invoke-virtual {v2, p1, p1}, Landroid/media/MediaPlayer;->setVolume(FF)V

    .line 241
    new-instance p1, Lcom/android/settings/device/UrHeroBgView$1;

    invoke-direct {p1, p0}, Lcom/android/settings/device/UrHeroBgView$1;-><init>(Lcom/android/settings/device/UrHeroBgView;)V

    invoke-virtual {v2, p1}, Landroid/media/MediaPlayer;->setOnVideoSizeChangedListener(Landroid/media/MediaPlayer$OnVideoSizeChangedListener;)V

    .line 252
    new-instance p1, Lcom/android/settings/device/UrHeroBgView$2;

    invoke-direct {p1, p0}, Lcom/android/settings/device/UrHeroBgView$2;-><init>(Lcom/android/settings/device/UrHeroBgView;)V

    invoke-virtual {v2, p1}, Landroid/media/MediaPlayer;->setOnInfoListener(Landroid/media/MediaPlayer$OnInfoListener;)V

    .line 262
    new-instance p1, Lcom/android/settings/device/UrHeroBgView$3;

    invoke-direct {p1, p0}, Lcom/android/settings/device/UrHeroBgView$3;-><init>(Lcom/android/settings/device/UrHeroBgView;)V

    invoke-virtual {v2, p1}, Landroid/media/MediaPlayer;->setOnPreparedListener(Landroid/media/MediaPlayer$OnPreparedListener;)V

    .line 280
    new-instance p1, Lcom/android/settings/device/UrHeroBgView$4;

    invoke-direct {p1, p0}, Lcom/android/settings/device/UrHeroBgView$4;-><init>(Lcom/android/settings/device/UrHeroBgView;)V

    invoke-virtual {v2, p1}, Landroid/media/MediaPlayer;->setOnCompletionListener(Landroid/media/MediaPlayer$OnCompletionListener;)V

    .line 295
    new-instance p1, Lcom/android/settings/device/UrHeroBgView$5;

    invoke-direct {p1, p0}, Lcom/android/settings/device/UrHeroBgView$5;-><init>(Lcom/android/settings/device/UrHeroBgView;)V

    invoke-virtual {v2, p1}, Landroid/media/MediaPlayer;->setOnErrorListener(Landroid/media/MediaPlayer$OnErrorListener;)V

    .line 303
    iput-object v2, p0, Lcom/android/settings/device/UrHeroBgView;->mediaPlayer:Landroid/media/MediaPlayer;

    .line 304
    invoke-virtual {v2}, Landroid/media/MediaPlayer;->prepareAsync()V
    :try_end_7f
    .catchall {:try_start_5 .. :try_end_7f} :catchall_85

    .line 308
    if-eqz v1, :cond_91

    .line 310
    :try_start_81
    invoke-virtual {v1}, Landroid/content/res/AssetFileDescriptor;->close()V
    :try_end_84
    .catchall {:try_start_81 .. :try_end_84} :catchall_8f

    goto :goto_8e

    .line 305
    :catchall_85
    move-exception v0

    .line 306
    :try_start_86
    invoke-direct {p0}, Lcom/android/settings/device/UrHeroBgView;->releaseMediaPlayer()V
    :try_end_89
    .catchall {:try_start_86 .. :try_end_89} :catchall_92

    .line 308
    if-eqz v1, :cond_91

    .line 310
    :try_start_8b
    invoke-virtual {v1}, Landroid/content/res/AssetFileDescriptor;->close()V
    :try_end_8e
    .catchall {:try_start_8b .. :try_end_8e} :catchall_8f

    .line 312
    :goto_8e
    goto :goto_91

    .line 311
    :catchall_8f
    move-exception v0

    goto :goto_8e

    .line 315
    :cond_91
    :goto_91
    return-void

    .line 308
    :catchall_92
    move-exception v0

    move-object p1, v0

    if-eqz v1, :cond_9b

    .line 310
    :try_start_96
    invoke-virtual {v1}, Landroid/content/res/AssetFileDescriptor;->close()V
    :try_end_99
    .catchall {:try_start_96 .. :try_end_99} :catchall_9a

    .line 312
    goto :goto_9b

    .line 311
    :catchall_9a
    move-exception v0

    .line 314
    :cond_9b
    :goto_9b
    throw p1
.end method

.method private updateCenterCropMatrix(II)V
    .registers 7

    .line 327
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    if-eqz v0, :cond_37

    if-lez p1, :cond_37

    if-lez p2, :cond_37

    iget v0, p0, Lcom/android/settings/device/UrHeroBgView;->videoWidth:I

    if-lez v0, :cond_37

    iget v0, p0, Lcom/android/settings/device/UrHeroBgView;->videoHeight:I

    if-gtz v0, :cond_11

    goto :goto_37

    .line 330
    :cond_11
    int-to-float p1, p1

    .line 331
    int-to-float p2, p2

    .line 332
    iget v0, p0, Lcom/android/settings/device/UrHeroBgView;->videoWidth:I

    int-to-float v0, v0

    .line 333
    iget v1, p0, Lcom/android/settings/device/UrHeroBgView;->videoHeight:I

    int-to-float v1, v1

    .line 334
    div-float v2, p1, v0

    div-float v3, p2, v1

    invoke-static {v2, v3}, Ljava/lang/Math;->max(FF)F

    move-result v2

    .line 335
    mul-float/2addr v0, v2

    div-float/2addr v0, p1

    .line 336
    mul-float/2addr v1, v2

    div-float/2addr v1, p2

    .line 337
    new-instance v2, Landroid/graphics/Matrix;

    invoke-direct {v2}, Landroid/graphics/Matrix;-><init>()V

    .line 338
    const/high16 v3, 0x3f000000    # 0.5f

    mul-float/2addr p1, v3

    mul-float/2addr p2, v3

    invoke-virtual {v2, v0, v1, p1, p2}, Landroid/graphics/Matrix;->setScale(FFFF)V

    .line 339
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView;->textureView:Landroid/view/TextureView;

    invoke-virtual {p1, v2}, Landroid/view/TextureView;->setTransform(Landroid/graphics/Matrix;)V

    .line 340
    return-void

    .line 328
    :cond_37
    :goto_37
    return-void
.end method


# virtual methods
.method protected onConfigurationChanged(Landroid/content/res/Configuration;)V
    .registers 2

    .line 178
    invoke-super {p0, p1}, Landroid/widget/FrameLayout;->onConfigurationChanged(Landroid/content/res/Configuration;)V

    .line 179
    invoke-direct {p0}, Lcom/android/settings/device/UrHeroBgView;->applyThemeColors()V

    .line 180
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView;->requestLayout()V

    .line 181
    return-void
.end method

.method protected onDetachedFromWindow()V
    .registers 1

    .line 395
    invoke-direct {p0}, Lcom/android/settings/device/UrHeroBgView;->releaseMediaPlayer()V

    .line 396
    invoke-super {p0}, Landroid/widget/FrameLayout;->onDetachedFromWindow()V

    .line 397
    return-void
.end method

.method protected onMeasure(II)V
    .registers 7

    .line 185
    invoke-super {p0, p1, p2}, Landroid/widget/FrameLayout;->onMeasure(II)V

    .line 186
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView;->getMeasuredWidth()I

    move-result p1

    .line 187
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView;->getMeasuredHeight()I

    move-result p2

    .line 188
    if-lez p1, :cond_53

    if-lez p2, :cond_53

    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    if-eqz v0, :cond_53

    .line 189
    nop

    .line 190
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    .line 189
    const/4 v1, 0x1

    const/high16 v2, 0x440c0000    # 560.0f

    invoke-static {v1, v2, v0}, Landroid/util/TypedValue;->applyDimension(IFLandroid/util/DisplayMetrics;)F

    move-result v0

    float-to-int v0, v0

    .line 192
    invoke-virtual {p0}, Lcom/android/settings/device/UrHeroBgView;->getResources()Landroid/content/res/Resources;

    move-result-object v2

    invoke-virtual {v2}, Landroid/content/res/Resources;->getConfiguration()Landroid/content/res/Configuration;

    move-result-object v2

    iget v2, v2, Landroid/content/res/Configuration;->orientation:I

    const/4 v3, 0x2

    if-ne v2, v3, :cond_32

    goto :goto_33

    :cond_32
    const/4 v1, 0x0

    .line 193
    :goto_33
    if-eqz v1, :cond_36

    goto :goto_44

    :cond_36
    int-to-float v1, p2

    const v2, 0x3f0f5c29    # 0.56f

    mul-float/2addr v1, v2

    float-to-int v1, v1

    invoke-static {v0, v1}, Ljava/lang/Math;->max(II)I

    move-result v0

    invoke-static {p2, v0}, Ljava/lang/Math;->min(II)I

    move-result p2

    .line 194
    :goto_44
    const/high16 v0, 0x40000000    # 2.0f

    invoke-static {p1, v0}, Landroid/view/View$MeasureSpec;->makeMeasureSpec(II)I

    move-result p1

    .line 195
    invoke-static {p2, v0}, Landroid/view/View$MeasureSpec;->makeMeasureSpec(II)I

    move-result p2

    .line 196
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView;->heroContainer:Landroid/widget/FrameLayout;

    invoke-virtual {v0, p1, p2}, Landroid/widget/FrameLayout;->measure(II)V

    .line 198
    :cond_53
    return-void
.end method

.method public onSurfaceTextureAvailable(Landroid/graphics/SurfaceTexture;II)V
    .registers 4

    .line 202
    invoke-direct {p0, p2, p3}, Lcom/android/settings/device/UrHeroBgView;->updateCenterCropMatrix(II)V

    .line 203
    iget-boolean p2, p0, Lcom/android/settings/device/UrHeroBgView;->playbackCompleted:Z

    if-eqz p2, :cond_8

    .line 204
    return-void

    .line 206
    :cond_8
    invoke-direct {p0, p1}, Lcom/android/settings/device/UrHeroBgView;->startVideo(Landroid/graphics/SurfaceTexture;)V

    .line 207
    return-void
.end method

.method public onSurfaceTextureDestroyed(Landroid/graphics/SurfaceTexture;)Z
    .registers 2

    .line 216
    invoke-direct {p0}, Lcom/android/settings/device/UrHeroBgView;->releaseMediaPlayer()V

    .line 217
    const/4 p1, 0x1

    return p1
.end method

.method public onSurfaceTextureSizeChanged(Landroid/graphics/SurfaceTexture;II)V
    .registers 4

    .line 211
    invoke-direct {p0, p2, p3}, Lcom/android/settings/device/UrHeroBgView;->updateCenterCropMatrix(II)V

    .line 212
    return-void
.end method

.method public onSurfaceTextureUpdated(Landroid/graphics/SurfaceTexture;)V
    .registers 2

    .line 223
    return-void
.end method

.method protected onWindowVisibilityChanged(I)V
    .registers 3

    .line 372
    invoke-super {p0, p1}, Landroid/widget/FrameLayout;->onWindowVisibilityChanged(I)V

    .line 373
    if-nez p1, :cond_7

    const/4 p1, 0x1

    goto :goto_8

    :cond_7
    const/4 p1, 0x0

    :goto_8
    iput-boolean p1, p0, Lcom/android/settings/device/UrHeroBgView;->isWindowVisible:Z

    .line 374
    iget-boolean p1, p0, Lcom/android/settings/device/UrHeroBgView;->playbackCompleted:Z

    if-eqz p1, :cond_f

    .line 375
    return-void

    .line 377
    :cond_f
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView;->mediaPlayer:Landroid/media/MediaPlayer;

    .line 378
    if-nez p1, :cond_14

    .line 379
    return-void

    .line 382
    :cond_14
    :try_start_14
    iget-boolean v0, p0, Lcom/android/settings/device/UrHeroBgView;->isWindowVisible:Z

    if-eqz v0, :cond_22

    .line 383
    invoke-virtual {p1}, Landroid/media/MediaPlayer;->isPlaying()Z

    move-result v0

    if-nez v0, :cond_2b

    .line 384
    invoke-virtual {p1}, Landroid/media/MediaPlayer;->start()V

    goto :goto_2b

    .line 386
    :cond_22
    invoke-virtual {p1}, Landroid/media/MediaPlayer;->isPlaying()Z

    move-result v0

    if-eqz v0, :cond_2b

    .line 387
    invoke-virtual {p1}, Landroid/media/MediaPlayer;->pause()V
    :try_end_2b
    .catchall {:try_start_14 .. :try_end_2b} :catchall_2c

    .line 390
    :cond_2b
    :goto_2b
    goto :goto_2d

    .line 389
    :catchall_2c
    move-exception p1

    .line 391
    :goto_2d
    return-void
.end method
