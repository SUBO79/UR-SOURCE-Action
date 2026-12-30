.class Lcom/mod/dualsignal/DualSignal$2;
.super Landroid/database/ContentObserver;
.source "DualSignal.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/mod/dualsignal/DualSignal;->ensureObserver(Landroid/content/Context;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic val$cr:Landroid/content/ContentResolver;


# direct methods
.method constructor <init>(Landroid/os/Handler;Landroid/content/ContentResolver;)V
    .registers 3

    .line 93
    iput-object p2, p0, Lcom/mod/dualsignal/DualSignal$2;->val$cr:Landroid/content/ContentResolver;

    invoke-direct {p0, p1}, Landroid/database/ContentObserver;-><init>(Landroid/os/Handler;)V

    return-void
.end method


# virtual methods
.method public onChange(Z)V
    .registers 2

    .line 95
    iget-object p1, p0, Lcom/mod/dualsignal/DualSignal$2;->val$cr:Landroid/content/ContentResolver;

    invoke-static {p1}, Lcom/mod/dualsignal/DualSignal;->-$$Nest$smreadEnabled(Landroid/content/ContentResolver;)Z

    move-result p1

    invoke-static {p1}, Lcom/mod/dualsignal/DualSignal;->-$$Nest$sfputsEnabled(Z)V

    .line 96
    invoke-static {}, Lcom/mod/dualsignal/DualSignal;->refreshAll()V

    .line 97
    return-void
.end method
