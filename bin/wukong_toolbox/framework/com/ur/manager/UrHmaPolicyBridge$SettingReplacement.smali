.class final Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;
.super Ljava/lang/Object;
.source "UrHmaPolicyBridge.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/ur/manager/UrHmaPolicyBridge;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x1a
    name = "SettingReplacement"
.end annotation


# instance fields
.field final name:Ljava/lang/String;

.field final value:Ljava/lang/String;


# direct methods
.method constructor <init>(Ljava/lang/String;Ljava/lang/String;)V
    .registers 3

    .line 971
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    .line 972
    iput-object p1, p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;->name:Ljava/lang/String;

    .line 973
    iput-object p2, p0, Lcom/ur/manager/UrHmaPolicyBridge$SettingReplacement;->value:Ljava/lang/String;

    return-void
.end method
