.class final Lcom/ur/manager/UrHmaPolicyBridge$PolicyUpdateReceiver;
.super Landroid/content/BroadcastReceiver;
.source "UrHmaPolicyBridge.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/ur/manager/UrHmaPolicyBridge;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x1a
    name = "PolicyUpdateReceiver"
.end annotation


# direct methods
.method private constructor <init>()V
    .registers 1

    .line 913
    invoke-direct {p0}, Landroid/content/BroadcastReceiver;-><init>()V

    return-void
.end method

.method synthetic constructor <init>(Lcom/ur/manager/UrHmaPolicyBridge$1;)V
    .registers 2

    .line 913
    invoke-direct {p0}, Lcom/ur/manager/UrHmaPolicyBridge$PolicyUpdateReceiver;-><init>()V

    return-void
.end method


# virtual methods
.method public onReceive(Landroid/content/Context;Landroid/content/Intent;)V
    .registers 4

    if-eqz p2, :cond_19

    .line 916
    const-string p1, "com.ur.manager.action.HMA_POLICY_CHANGED"

    invoke-virtual {p2}, Landroid/content/Intent;->getAction()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p1

    if-nez p1, :cond_f

    goto :goto_19

    .line 919
    :cond_f
    invoke-virtual {p2}, Landroid/content/Intent;->getExtras()Landroid/os/Bundle;

    move-result-object p1

    if-nez p1, :cond_16

    goto :goto_19

    .line 923
    :cond_16
    invoke-static {p1}, Lcom/ur/manager/UrHmaPolicyBridge;->access$100(Landroid/os/Bundle;)V

    :cond_19
    :goto_19
    return-void
.end method
