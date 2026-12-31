.class final Lcom/android/contacts/ContactsGlassHelper$4;
.super Ljava/lang/Object;
.source "ContactsGlassHelper.java"

# interfaces
.implements Landroid/view/ViewTreeObserver$OnGlobalLayoutListener;


# instance fields
.field private final mRef:Ljava/lang/ref/WeakReference;


# direct methods
.method constructor <init>(Landroid/app/Activity;)V
    .locals 1

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    new-instance v0, Ljava/lang/ref/WeakReference;

    invoke-direct {v0, p1}, Ljava/lang/ref/WeakReference;-><init>(Landroid/app/Activity;)V

    iput-object v0, p0, Lcom/android/contacts/ContactsGlassHelper$4;->mRef:Ljava/lang/ref/WeakReference;

    return-void
.end method


# virtual methods
.method public onGlobalLayout()V
    .locals 1

    invoke-static {}, Lcom/android/contacts/ContactsGlassHelper;->isEnabled()Z

    move-result v0

    if-nez v0, :cond_0

    return-void

    :cond_0
    iget-object v0, p0, Lcom/android/contacts/ContactsGlassHelper$4;->mRef:Ljava/lang/ref/WeakReference;

    invoke-virtual {v0}, Ljava/lang/ref/WeakReference;->get()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/app/Activity;

    if-eqz v0, :cond_1

    invoke-static {v0}, Lcom/android/contacts/ContactsGlassHelper;->syncActivitySurfaces(Landroid/app/Activity;)V

    :cond_1
    return-void
.end method
