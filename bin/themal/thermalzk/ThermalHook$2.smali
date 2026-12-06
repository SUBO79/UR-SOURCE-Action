.class Lcom/thermalzk/ThermalHook$2;
.super Landroid/content/BroadcastReceiver;
.source "ThermalHook.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/thermalzk/ThermalHook;->init()V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lcom/thermalzk/ThermalHook;


# direct methods
.method constructor <init>(Lcom/thermalzk/ThermalHook;)V
    .registers 2
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010
        }
        names = {
            null
        }
    .end annotation

    .line 121
    iput-object p1, p0, Lcom/thermalzk/ThermalHook$2;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-direct {p0}, Landroid/content/BroadcastReceiver;-><init>()V

    return-void
.end method


# virtual methods
.method public onReceive(Landroid/content/Context;Landroid/content/Intent;)V
    .registers 4

    .line 124
    const-string p1, "android.intent.action.SCREEN_OFF"

    invoke-virtual {p2}, Landroid/content/Intent;->getAction()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_12

    .line 125
    iget-object p0, p0, Lcom/thermalzk/ThermalHook$2;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p0}, Lcom/thermalzk/ThermalHook;->-$$Nest$mhandleScreenOff(Lcom/thermalzk/ThermalHook;)V

    return-void

    .line 126
    :cond_12
    const-string p1, "android.intent.action.SCREEN_ON"

    invoke-virtual {p2}, Landroid/content/Intent;->getAction()Ljava/lang/String;

    move-result-object p2

    invoke-virtual {p1, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_23

    .line 127
    iget-object p0, p0, Lcom/thermalzk/ThermalHook$2;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p0}, Lcom/thermalzk/ThermalHook;->-$$Nest$mhandleScreenOn(Lcom/thermalzk/ThermalHook;)V

    :cond_23
    return-void
.end method
