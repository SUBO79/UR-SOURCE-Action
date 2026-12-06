.class Lcom/thermalzk/ThermalHook$3;
.super Landroid/database/ContentObserver;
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
.method constructor <init>(Lcom/thermalzk/ThermalHook;Landroid/os/Handler;)V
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

    .line 133
    iput-object p1, p0, Lcom/thermalzk/ThermalHook$3;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-direct {p0, p2}, Landroid/database/ContentObserver;-><init>(Landroid/os/Handler;)V

    return-void
.end method


# virtual methods
.method public onChange(Z)V
    .registers 2

    .line 136
    iget-object p0, p0, Lcom/thermalzk/ThermalHook$3;->this$0:Lcom/thermalzk/ThermalHook;

    invoke-static {p0}, Lcom/thermalzk/ThermalHook;->-$$Nest$mupdateConfig(Lcom/thermalzk/ThermalHook;)V

    return-void
.end method
