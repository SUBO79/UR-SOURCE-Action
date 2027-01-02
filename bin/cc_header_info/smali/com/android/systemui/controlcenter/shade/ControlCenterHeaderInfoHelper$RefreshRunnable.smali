.class public final Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper$RefreshRunnable;
.super Ljava/lang/Object;
.source "ControlCenterHeaderInfoHelper.java"

# interfaces
.implements Ljava/lang/Runnable;


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x1a
    name = "RefreshRunnable"
.end annotation


# instance fields
.field private final mHeaderRef:Ljava/lang/ref/WeakReference;


# direct methods
.method constructor <init>(Landroid/view/ViewGroup;)V
    .locals 1

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    new-instance v0, Ljava/lang/ref/WeakReference;

    invoke-direct {v0, p1}, Ljava/lang/ref/WeakReference;-><init>(Ljava/lang/Object;)V

    iput-object v0, p0, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper$RefreshRunnable;->mHeaderRef:Ljava/lang/ref/WeakReference;

    return-void
.end method


# virtual methods
.method public run()V
    .locals 2

    :try_start_0
    iget-object v0, p0, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper$RefreshRunnable;->mHeaderRef:Ljava/lang/ref/WeakReference;

    invoke-virtual {v0}, Ljava/lang/ref/WeakReference;->get()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/view/ViewGroup;

    if-nez v0, :cond_0

    return-void

    :cond_0
    invoke-static {v0, p0}, Lcom/android/systemui/controlcenter/shade/ControlCenterHeaderInfoHelper;->onTick(Landroid/view/ViewGroup;Ljava/lang/Runnable;)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    :catch_0
    return-void
.end method
