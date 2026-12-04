.class Lcom/android/settings/device/UrHeroBgView$1;
.super Ljava/lang/Object;
.source "UrHeroBgView.java"

# interfaces
.implements Landroid/media/MediaPlayer$OnVideoSizeChangedListener;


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

    .line 241
    iput-object p1, p0, Lcom/android/settings/device/UrHeroBgView$1;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onVideoSizeChanged(Landroid/media/MediaPlayer;II)V
    .registers 4

    .line 244
    if-lez p2, :cond_27

    if-lez p3, :cond_27

    .line 245
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$1;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1, p2}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fputvideoWidth(Lcom/android/settings/device/UrHeroBgView;I)V

    .line 246
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$1;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1, p3}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fputvideoHeight(Lcom/android/settings/device/UrHeroBgView;I)V

    .line 247
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$1;->this$0:Lcom/android/settings/device/UrHeroBgView;

    iget-object p2, p0, Lcom/android/settings/device/UrHeroBgView$1;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p2}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgettextureView(Lcom/android/settings/device/UrHeroBgView;)Landroid/view/TextureView;

    move-result-object p2

    invoke-virtual {p2}, Landroid/view/TextureView;->getWidth()I

    move-result p2

    iget-object p3, p0, Lcom/android/settings/device/UrHeroBgView$1;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p3}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgettextureView(Lcom/android/settings/device/UrHeroBgView;)Landroid/view/TextureView;

    move-result-object p3

    invoke-virtual {p3}, Landroid/view/TextureView;->getHeight()I

    move-result p3

    invoke-static {p1, p2, p3}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$mupdateCenterCropMatrix(Lcom/android/settings/device/UrHeroBgView;II)V

    .line 249
    :cond_27
    return-void
.end method
