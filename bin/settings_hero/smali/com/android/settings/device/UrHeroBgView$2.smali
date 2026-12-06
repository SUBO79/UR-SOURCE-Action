.class Lcom/android/settings/device/UrHeroBgView$2;
.super Ljava/lang/Object;
.source "UrHeroBgView.java"

# interfaces
.implements Landroid/media/MediaPlayer$OnInfoListener;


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

    .line 252
    iput-object p1, p0, Lcom/android/settings/device/UrHeroBgView$2;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onInfo(Landroid/media/MediaPlayer;II)Z
    .registers 4

    .line 255
    const/4 p1, 0x3

    if-ne p2, p1, :cond_8

    .line 256
    iget-object p1, p0, Lcom/android/settings/device/UrHeroBgView$2;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {p1}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$mfadeInVideo(Lcom/android/settings/device/UrHeroBgView;)V

    .line 258
    :cond_8
    const/4 p1, 0x0

    return p1
.end method
