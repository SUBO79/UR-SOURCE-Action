.class public Lcom/miui/powerkeeper/utils/ForceMaxFps;
.super Ljava/lang/Object;
.source "ForceMaxFps.java"


# direct methods
.method public constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

# Reads Settings.System.getInt(cr, "force_max_fps", 1) != 0 dynamically (no stale cache).
# Default 1 matches tweaks.php ("defaultValue" => 1).
# Returns false (safe default) if context/resolver is null or read throws.
.method public static isForceMaxFps(Landroid/content/Context;)Z
    .locals 3

    if-eqz p0, :cond_false

    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    if-eqz v0, :cond_false

    const-string v1, "force_max_fps"

    const/4 v2, 0x1

    invoke-static {v0, v1, v2}, Landroid/provider/Settings$System;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v0
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    if-eqz v0, :cond_false

    const/4 v0, 0x1

    return v0

    :catch_0
    move-exception v0

    :cond_false
    const/4 v0, 0x0

    return v0
.end method
