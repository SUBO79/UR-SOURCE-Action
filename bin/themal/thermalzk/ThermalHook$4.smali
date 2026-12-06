.class Lcom/thermalzk/ThermalHook$4;
.super Ljava/lang/Object;
.source "ThermalHook.java"

# interfaces
.implements Ljava/lang/Runnable;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/thermalzk/ThermalHook;->schedulePerAppSconfigApply(Ljava/lang/String;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lcom/thermalzk/ThermalHook;

.field final synthetic val$packageName:Ljava/lang/String;


# direct methods
.method constructor <init>(Lcom/thermalzk/ThermalHook;Ljava/lang/String;)V
    .registers 3
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010,
            0x1010
        }
        names = {
            null,
            null
        }
    .end annotation

    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()V"
        }
    .end annotation

    .line 361
    iput-object p1, p0, Lcom/thermalzk/ThermalHook$4;->this$0:Lcom/thermalzk/ThermalHook;

    iput-object p2, p0, Lcom/thermalzk/ThermalHook$4;->val$packageName:Ljava/lang/String;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public run()V
    .registers 3

    .line 364
    iget-object v0, p0, Lcom/thermalzk/ThermalHook$4;->this$0:Lcom/thermalzk/ThermalHook;

    const/4 v1, 0x0

    invoke-static {v0, v1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fputmPendingPerAppApply(Lcom/thermalzk/ThermalHook;Ljava/lang/Runnable;)V

    .line 365
    iget-object v0, p0, Lcom/thermalzk/ThermalHook$4;->val$packageName:Ljava/lang/String;

    iget-object v1, p0, Lcom/thermalzk/ThermalHook$4;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {v1}, Lcom/thermalzk/ThermalHook;->-$$Nest$fgetmCurrentForegroundPkg(Lcom/thermalzk/ThermalHook;)Ljava/lang/String;

    move-result-object v1

    invoke-static {v0, v1}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z

    move-result v0

    if-eqz v0, :cond_1b

    .line 366
    iget-object v0, p0, Lcom/thermalzk/ThermalHook$4;->this$0:Lcom/thermalzk/ThermalHook;

    iget-object p0, p0, Lcom/thermalzk/ThermalHook$4;->val$packageName:Ljava/lang/String;

    invoke-static {v0, p0}, Lcom/thermalzk/ThermalHook;->-$$Nest$mcheckAndApplyPerAppSconfig(Lcom/thermalzk/ThermalHook;Ljava/lang/String;)V

    :cond_1b
    return-void
.end method
