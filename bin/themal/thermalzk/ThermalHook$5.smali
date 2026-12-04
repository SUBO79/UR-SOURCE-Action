.class Lcom/thermalzk/ThermalHook$5;
.super Landroid/os/FileObserver;
.source "ThermalHook.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/thermalzk/ThermalHook;->setupFileObserver()V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lcom/thermalzk/ThermalHook;


# direct methods
.method constructor <init>(Lcom/thermalzk/ThermalHook;Ljava/io/File;I)V
    .registers 4
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010,
            0x0,
            0x0
        }
        names = {
            null,
            null,
            null
        }
    .end annotation

    .line 397
    iput-object p1, p0, Lcom/thermalzk/ThermalHook$5;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-direct {p0, p2, p3}, Landroid/os/FileObserver;-><init>(Ljava/io/File;I)V

    return-void
.end method


# virtual methods
.method public onEvent(ILjava/lang/String;)V
    .registers 3

    const/4 p2, 0x2

    if-ne p1, p2, :cond_31

    .line 401
    iget-object p1, p0, Lcom/thermalzk/ThermalHook$5;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmPerAppMode(Lcom/thermalzk/ThermalHook;)Z

    move-result p1

    if-nez p1, :cond_31

    iget-object p1, p0, Lcom/thermalzk/ThermalHook$5;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmIsHookEnabled(Lcom/thermalzk/ThermalHook;)Z

    move-result p1

    if-eqz p1, :cond_31

    iget-object p1, p0, Lcom/thermalzk/ThermalHook$5;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmIsScreenOn(Lcom/thermalzk/ThermalHook;)Z

    move-result p1

    if-eqz p1, :cond_31

    iget-object p1, p0, Lcom/thermalzk/ThermalHook$5;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmGlobalSconfigValue(Lcom/thermalzk/ThermalHook;)I

    move-result p1

    if-eqz p1, :cond_31

    .line 403
    iget-object p1, p0, Lcom/thermalzk/ThermalHook$5;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmHandler(Lcom/thermalzk/ThermalHook;)Landroid/os/Handler;

    move-result-object p1

    new-instance p2, Lcom/thermalzk/ThermalHook$5$1;

    invoke-direct {p2, p0}, Lcom/thermalzk/ThermalHook$5$1;-><init>(Lcom/thermalzk/ThermalHook$5;)V

    invoke-virtual {p1, p2}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    :cond_31
    return-void
.end method
