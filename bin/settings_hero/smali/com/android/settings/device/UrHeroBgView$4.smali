.class Lcom/android/settings/device/UrHeroBgView$4;
.super Ljava/lang/Object;
.source "UrHeroBgView.java"

# interfaces
.implements Landroid/media/MediaPlayer$OnCompletionListener;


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

    .line 280
    iput-object p1, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onCompletion(Landroid/media/MediaPlayer;)V
    .registers 3

    .line 283
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    const/4 v0, 0x1

    invoke-static {p1, v0}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fputplaybackCompleted(Lcom/android/settings/device/UrHeroBgView;Z)V

    .line 284
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgetlastFrameBitmap(Lcom/android/settings/device/UrHeroBgView;)Landroid/graphics/Bitmap;

    move-result-object p1

    if-eqz p1, :cond_25

    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgetposterView(Lcom/android/settings/device/UrHeroBgView;)Landroid/widget/ImageView;

    move-result-object p1

    if-eqz p1, :cond_25

    .line 285
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgetposterView(Lcom/android/settings/device/UrHeroBgView;)Landroid/widget/ImageView;

    move-result-object p1

    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {v0}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgetlastFrameBitmap(Lcom/android/settings/device/UrHeroBgView;)Landroid/graphics/Bitmap;

    move-result-object v0

    invoke-virtual {p1, v0}, Landroid/widget/ImageView;->setImageBitmap(Landroid/graphics/Bitmap;)V

    .line 287
    :cond_25
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgettextureView(Lcom/android/settings/device/UrHeroBgView;)Landroid/view/TextureView;

    move-result-object p1

    if-eqz p1, :cond_44

    .line 288
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgettextureView(Lcom/android/settings/device/UrHeroBgView;)Landroid/view/TextureView;

    move-result-object p1

    invoke-virtual {p1}, Landroid/view/TextureView;->animate()Landroid/view/ViewPropertyAnimator;

    move-result-object p1

    invoke-virtual {p1}, Landroid/view/ViewPropertyAnimator;->cancel()V

    .line 289
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgettextureView(Lcom/android/settings/device/UrHeroBgView;)Landroid/view/TextureView;

    move-result-object p1

    const/4 v0, 0x0

    invoke-virtual {p1, v0}, Landroid/view/TextureView;->setAlpha(F)V

    .line 291
    :cond_44
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$4;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$mreleaseMediaPlayer(Lcom/android/settings/device/UrHeroBgView;)V

    .line 292
    return-void
.end method
