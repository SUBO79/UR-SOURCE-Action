.class final Lcom/android/contacts/ContactsGlassHelper$1;
.super Landroid/database/ContentObserver;
.source "ContactsGlassHelper.java"


# direct methods
.method constructor <init>(Landroid/os/Handler;)V
    .locals 0

    invoke-direct {p0, p1}, Landroid/database/ContentObserver;-><init>(Landroid/os/Handler;)V

    return-void
.end method


# virtual methods
.method public onChange(Z)V
    .locals 0

    invoke-static {}, Lcom/android/contacts/ContactsGlassHelper;->onSettingsChanged()V

    return-void
.end method
