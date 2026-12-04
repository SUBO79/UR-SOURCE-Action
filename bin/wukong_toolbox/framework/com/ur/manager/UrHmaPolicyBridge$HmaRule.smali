.class final Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;
.super Ljava/lang/Object;
.source "UrHmaPolicyBridge.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/ur/manager/UrHmaPolicyBridge;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x1a
    name = "HmaRule"
.end annotation


# instance fields
.field final extraHiddenPackages:[Ljava/lang/String;

.field final extraVisiblePackages:[Ljava/lang/String;

.field final flags:I


# direct methods
.method constructor <init>(I[Ljava/lang/String;[Ljava/lang/String;)V
    .registers 4

    .line 935
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    and-int/lit8 p1, p1, 0xf

    .line 936
    iput p1, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->flags:I

    const/4 p1, 0x0

    if-eqz p2, :cond_b

    goto :goto_d

    .line 942
    :cond_b
    new-array p2, p1, [Ljava/lang/String;

    :goto_d
    iput-object p2, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->extraHiddenPackages:[Ljava/lang/String;

    if-eqz p3, :cond_12

    goto :goto_14

    .line 943
    :cond_12
    new-array p3, p1, [Ljava/lang/String;

    :goto_14
    iput-object p3, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->extraVisiblePackages:[Ljava/lang/String;

    return-void
.end method


# virtual methods
.method hasAppListPrivacy()Z
    .registers 3

    .line 951
    iget v0, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->flags:I

    const/4 v1, 0x1

    and-int/2addr v0, v1

    if-eqz v0, :cond_7

    return v1

    :cond_7
    const/4 v0, 0x0

    return v0
.end method

.method hidesAccessibility()Z
    .registers 2

    .line 959
    iget v0, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->flags:I

    and-int/lit8 v0, v0, 0x4

    if-eqz v0, :cond_8

    const/4 v0, 0x1

    return v0

    :cond_8
    const/4 v0, 0x0

    return v0
.end method

.method hidesDevOptions()Z
    .registers 2

    .line 955
    iget v0, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->flags:I

    and-int/lit8 v0, v0, 0x2

    if-eqz v0, :cond_8

    const/4 v0, 0x1

    return v0

    :cond_8
    const/4 v0, 0x0

    return v0
.end method

.method isEnabled()Z
    .registers 2

    .line 947
    iget v0, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->flags:I

    and-int/lit8 v0, v0, 0x7

    if-eqz v0, :cond_8

    const/4 v0, 0x1

    return v0

    :cond_8
    const/4 v0, 0x0

    return v0
.end method

.method useWhitelistMode()Z
    .registers 2

    .line 963
    iget v0, p0, Lcom/ur/manager/UrHmaPolicyBridge$HmaRule;->flags:I

    and-int/lit8 v0, v0, 0x8

    if-nez v0, :cond_8

    const/4 v0, 0x1

    return v0

    :cond_8
    const/4 v0, 0x0

    return v0
.end method
