.class Lcom/mod/dualsignal/DualSignal$1;
.super Ljava/lang/Object;
.source "DualSignal.java"

# interfaces
.implements Ljava/lang/Runnable;


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/mod/dualsignal/DualSignal;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# direct methods
.method constructor <init>()V
    .registers 1

    .line 70
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public run()V
    .registers 1

    .line 71
    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->-$$Nest$smrefreshNow()V

    return-void
.end method
