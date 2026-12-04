.class final Lcom/android/settings/vie/extra/WallpaperBlur$BlurObserver;
.super Landroid/database/ContentObserver;
.source "WallpaperBlur.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/android/settings/vie/extra/WallpaperBlur;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x1a
    name = "BlurObserver"
.end annotation


# instance fields
.field private final target:Lcom/android/settings/vie/extra/WallpaperBlur;


# direct methods
.method constructor <init>(Lcom/android/settings/vie/extra/WallpaperBlur;Landroid/os/Handler;)V
    .registers 3

    .line 22
    invoke-direct {p0, p2}, Landroid/database/ContentObserver;-><init>(Landroid/os/Handler;)V

    .line 23
    iput-object p1, p0, Lcom/android/settings/vie/extra/WallpaperBlur$BlurObserver;->target:Lcom/android/settings/vie/extra/WallpaperBlur;

    .line 24
    return-void
.end method


# virtual methods
.method public onChange(Z)V
    .registers 2

    .line 28
    iget-object p1, p0, Lcom/android/settings/vie/extra/WallpaperBlur$BlurObserver;->target:Lcom/android/settings/vie/extra/WallpaperBlur;

    invoke-static {p1}, Lcom/android/settings/vie/extra/WallpaperBlur;->-$$Nest$mupdateBlur(Lcom/android/settings/vie/extra/WallpaperBlur;)V

    .line 29
    return-void
.end method
