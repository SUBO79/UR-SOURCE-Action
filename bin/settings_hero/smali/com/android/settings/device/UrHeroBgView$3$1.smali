.class Lcom/android/settings/device/UrHeroBgView$3$1;
.super Ljava/lang/Object;
.source "UrHeroBgView.java"

# interfaces
.implements Ljava/lang/Runnable;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/android/settings/device/UrHeroBgView$3;->onPrepared(Landroid/media/MediaPlayer;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$1:Lcom/android/settings/device/UrHeroBgView$3;


# direct methods
.method constructor <init>(Lcom/android/settings/device/UrHeroBgView$3;)V
    .registers 2
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010
        }
        names = {
            null
        }
    .end annotation

    .line 269
    iput-object p1, p0, Lcom/android/settings/device/UrHeroBgView$3$1;->this$1:Lcom/android/settings/device/UrHeroBgView$3;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public run()V
    .registers 2

    .line 272
    iget-object v0, p0, Lcom/android/settings/device/UrHeroBgView$3$1;->this$1:Lcom/android/settings/device/UrHeroBgView$3;

    iget-object v0, v0, Lcom/android/settings/device/UrHeroBgView$3;->this$0:Lcom/android/settings/device/UrHeroBgView;

    invoke-static {v0}, Lcom/android/settings/device/UrHeroBgView;->-$$Nest$mfadeInVideo(Lcom/android/settings/device/UrHeroBgView;)V

    .line 273
    return-void
.end method
