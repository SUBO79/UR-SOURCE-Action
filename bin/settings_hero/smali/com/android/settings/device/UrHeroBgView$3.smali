.class Lcom/android/settings/device/UrHeroBgView$3;
.super Ljava/lang/Object;
.source "UrHeroBgView.java"

# interfaces
.implements Landroid/media/MediaPlayer$OnPreparedListener;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/android/settings/device/UrHeroBgView;->startVideo(Landroid/graphics/SurfaceTexture;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lcom/android/settings/device/UrHeroBgView;


# direct methods
.method constructor <init>(Lcom/android/settings/device/UrHeroBgView;)V
    .registers 2
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010
        }
        names = {
            null
        }
    .end annotation

    .line 262
    iput-object p1, p0, Lcom/android/settings/device/UrHeroBgView$3;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onPrepared(Landroid/media/MediaPlayer;)V
    .registers 5

    .line 266
    :try_start_0
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView$3;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {v0}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgetisWindowVisible(Lcom/android/settings/device/UrHeroBgView;)Z

    move-result v0

    if-eqz v0, :cond_b

    .line 267
    invoke-virtual {p1}, Landroid/media/MediaPlayer;->start()V

    .line 269
    :cond_b
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$3;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgettextureView(Lcom/android/settings/device/UrHeroBgView;)Landroid/view/TextureView;

    move-result-object p1

    new-instance v0, Lcom/android/settings/device/UrHeroBgView$3$1;

    invoke-direct {v0, p0}, Lcom/android/settings/device/UrHeroBgView$3$1;-><init>(Lcom/android/settings/device/UrHeroBgView$3;)V

    const-wide/16 v1, 0xb4

    invoke-virtual {p1, v0, v1, v2}, Landroid/view/TextureView;->postDelayed(Ljava/lang/Runnable;J)Z
    :try_end_1b
    .catchall {:try_start_0 .. :try_end_1b} :catchall_1c

    .line 276
    goto :goto_1d

    .line 275
    :catchall_1c
    move-exception p1

    .line 277
    :goto_1d
    return-void
.end method
