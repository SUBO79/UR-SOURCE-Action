.class Lcom/thermalzk/ThermalHook$1;
.super Landroid/os/Handler;
.source "ThermalHook.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/thermalzk/ThermalHook;-><init>(Landroid/content/Context;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lcom/thermalzk/ThermalHook;


# direct methods
.method constructor <init>(Lcom/thermalzk/ThermalHook;Landroid/os/Looper;)V
    .registers 3
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010,
            0x0
        }
        names = {
            null,
            null
        }
    .end annotation

    .line 72
    iput-object p1, p0, Lcom/thermalzk/ThermalHook$1;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-direct {p0, p2}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    return-void
.end method


# virtual methods
.method public handleMessage(Landroid/os/Message;)V
    .registers 3

    .line 76
    :try_start_0
    iget-object v0, p1, Landroid/os/Message;->obj:Ljava/lang/Object;

    instance-of v0, v0, Lmiui/process/ForegroundInfo;

    if-eqz v0, :cond_4c

    .line 77
    iget-object p1, p1, Landroid/os/Message;->obj:Ljava/lang/Object;

    check-cast p1, Lmiui/process/ForegroundInfo;

    .line 78
    iget-object v0, p0, Lcom/thermalzk/ThermalHook$1;->this$0:Lcom/thermalzk/ThermalHook;

    iget-object p1, p1, Lmiui/process/ForegroundInfo;->mForegroundPackageName:Ljava/lang/String;

    invoke-static {v0, p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fputmCurrentForegroundPkg(Lcom/thermalzk/ThermalHook;Ljava/lang/String;)V

    .line 81
    iget-object p1, p0, Lcom/thermalzk/ThermalHook$1;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmIsHookEnabled(Lcom/thermalzk/ThermalHook;)Z

    move-result p1

    if-eqz p1, :cond_4c

    iget-object p1, p0, Lcom/thermalzk/ThermalHook$1;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmPerAppMode(Lcom/thermalzk/ThermalHook;)Z

    move-result p1

    if-eqz p1, :cond_4c

    iget-object p1, p0, Lcom/thermalzk/ThermalHook$1;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmIsScreenOn(Lcom/thermalzk/ThermalHook;)Z

    move-result p1

    if-eqz p1, :cond_4c

    .line 82
    iget-object p1, p0, Lcom/thermalzk/ThermalHook$1;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmThermalConfigMap(Lcom/thermalzk/ThermalHook;)Ljava/util/Map;

    move-result-object p1

    iget-object v0, p0, Lcom/thermalzk/ThermalHook$1;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {v0}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmCurrentForegroundPkg(Lcom/thermalzk/ThermalHook;)Ljava/lang/String;

    move-result-object v0

    invoke-interface {p1, v0}, Ljava/util/Map;->containsKey(Ljava/lang/Object;)Z

    move-result p1
    :try_end_39
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_39} :catch_4d

    .line 87
    iget-object p0, p0, Lcom/thermalzk/ThermalHook$1;->this$0:Lcom/thermalzk/ThermalHook;

    if-eqz p1, :cond_45

    .line 83
    :try_start_3d
    invoke-static {p0}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmCurrentForegroundPkg(Lcom/thermalzk/ThermalHook;)Ljava/lang/String;

    move-result-object p1

    invoke-static {p0, p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$mschedulePerAppSconfigApply(Lcom/thermalzk/ThermalHook;Ljava/lang/String;)V

    return-void

    .line 87
    :cond_45
    invoke-static {p0}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmCurrentForegroundPkg(Lcom/thermalzk/ThermalHook;)Ljava/lang/String;

    move-result-object p1

    invoke-static {p0, p1}, Lcom/thermalzk/ThermalHook;->-$$Nest$mcheckAndApplyPerAppSconfig(Lcom/thermalzk/ThermalHook;Ljava/lang/String;)V
    :try_end_4c
    .catch Ljava/lang/Exception; {:try_start_3d .. :try_end_4c} :catch_4d

    :cond_4c
    return-void

    :catch_4d
    move-exception p0

    .line 92
    const-string p1, "ThermalHook"

    const-string v0, "Error handling ForegroundInfo message"

    invoke-static {p1, v0, p0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-void
.end method
