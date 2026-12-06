.class Lcom/thermalzk/ThermalHook$5$1;
.super Ljava/lang/Object;
.source "ThermalHook.java"

# interfaces
.implements Ljava/lang/Runnable;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/thermalzk/ThermalHook$5;->onEvent(ILjava/lang/String;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$1:Lcom/thermalzk/ThermalHook$5;


# direct methods
.method constructor <init>(Lcom/thermalzk/ThermalHook$5;)V
    .registers 2
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010
        }
        names = {
            null
        }
    .end annotation

    .line 403
    iput-object p1, p0, Lcom/thermalzk/ThermalHook$5$1;->this$1:Lcom/thermalzk/ThermalHook$5;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public run()V
    .registers 1

    .line 406
    iget-object p0, p0, Lcom/thermalzk/ThermalHook$5$1;->this$1:Lcom/thermalzk/ThermalHook$5;

    iget-object p0, p0, Lcom/thermalzk/ThermalHook$5;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p0}, Lcom/thermalzk/ThermalHook;->-$$Nest$menforceGlobalSconfig(Lcom/thermalzk/ThermalHook;)V

    return-void
.end method
