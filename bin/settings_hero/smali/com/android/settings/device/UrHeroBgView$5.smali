.class Lcom/android/settings/device/UrHeroBgView$5;
.super Ljava/lang/Object;
.source "UrHeroBgView.java"

# interfaces
.implements Landroid/media/MediaPlayer$OnErrorListener;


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

    .line 295
    iput-object p1, p0, Lcom/android/settings/device/UrHeroBgView$5;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onError(Landroid/media/MediaPlayer;II)Z
    .registers 4

    .line 298
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$5;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$fgettextureView(Lcom/android/settings/device/UrHeroBgView;)Landroid/view/TextureView;

    move-result-object p1

    const/4 p2, 0x0

    invoke-virtual {p1, p2}, Landroid/view/TextureView;->setAlpha(F)V

    .line 299
    const/4 p1, 0x1

    return p1
.end method
