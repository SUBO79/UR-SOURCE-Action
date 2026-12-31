.class final Lcom/android/mms/MmsGlassHelper$1;
.super Landroid/database/ContentObserver;
.source "MmsGlassHelper.java"


# direct methods
.method constructor <init>(Landroid/os/Handler;)V
    .locals 0

    invoke-direct {p0, p1}, Landroid/database/ContentObserver;-><init>(Landroid/os/Handler;)V

    return-void
.end method


# virtual methods
.method public onChange(Z)V
    .locals 0

    invoke-static {}, Lcom/android/mms/MmsGlassHelper;->onSettingsChanged()V

    return-void
.end method
