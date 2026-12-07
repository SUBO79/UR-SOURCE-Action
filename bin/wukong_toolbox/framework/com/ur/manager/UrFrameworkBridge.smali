.class public final Lcom/ur/manager/UrFrameworkBridge;
.super Ljava/lang/Object;
.source "UrFrameworkBridge.java"


# static fields
.field private static final CURRENT_APP:Ljava/lang/reflect/Method;

.field private static final CURRENT_PACKAGE:Ljava/lang/reflect/Method;

.field private static final CURRENT_THREAD:Ljava/lang/reflect/Method;

.field private static final EXTRA_ALGORITHM:Ljava/lang/String; = "algorithm"

.field private static final EXTRA_ALIAS:Ljava/lang/String; = "alias"

.field private static final EXTRA_ATTESTATION_CHALLENGE:Ljava/lang/String; = "attestation_challenge"

.field private static final EXTRA_ATTEST_ALIAS:Ljava/lang/String; = "attest_alias"

.field private static final EXTRA_ATTEST_DOMAIN:Ljava/lang/String; = "attest_domain"

.field private static final EXTRA_ATTEST_NAMESPACE:Ljava/lang/String; = "attest_namespace"

.field private static final EXTRA_BRAND:Ljava/lang/String; = "brand"

.field private static final EXTRA_CERTIFICATE:Ljava/lang/String; = "certificate"

.field private static final EXTRA_CERTIFICATE_CHAIN:Ljava/lang/String; = "certificate_chain"

.field private static final EXTRA_CERTIFICATE_NOT_AFTER:Ljava/lang/String; = "certificate_not_after"

.field private static final EXTRA_CERTIFICATE_NOT_BEFORE:Ljava/lang/String; = "certificate_not_before"

.field private static final EXTRA_CERTIFICATE_SERIAL:Ljava/lang/String; = "certificate_serial"

.field private static final EXTRA_CERTIFICATE_SUBJECT:Ljava/lang/String; = "certificate_subject"

.field private static final EXTRA_DEVICE:Ljava/lang/String; = "device"

.field private static final EXTRA_DIGESTS:Ljava/lang/String; = "digests"

.field private static final EXTRA_DOMAIN:Ljava/lang/String; = "domain"

.field private static final EXTRA_EC_CURVE:Ljava/lang/String; = "ec_curve"

.field private static final EXTRA_ENTROPY:Ljava/lang/String; = "entropy"

.field private static final EXTRA_FLAGS:Ljava/lang/String; = "flags"

.field private static final EXTRA_IMEI:Ljava/lang/String; = "imei"

.field private static final EXTRA_INTERCEPTED:Ljava/lang/String; = "intercepted"

.field private static final EXTRA_KEY_SIZE:Ljava/lang/String; = "key_size"

.field private static final EXTRA_MANUFACTURER:Ljava/lang/String; = "manufacturer"

.field private static final EXTRA_MEID:Ljava/lang/String; = "meid"

.field private static final EXTRA_MODEL:Ljava/lang/String; = "model"

.field private static final EXTRA_NAMESPACE:Ljava/lang/String; = "namespace"

.field private static final EXTRA_PRODUCT:Ljava/lang/String; = "product"

.field private static final EXTRA_PURPOSES:Ljava/lang/String; = "purposes"

.field private static final EXTRA_RSA_PUBLIC_EXPONENT:Ljava/lang/String; = "rsa_public_exponent"

.field private static final EXTRA_SECOND_IMEI:Ljava/lang/String; = "second_imei"

.field private static final EXTRA_SECURITY_LEVEL:Ljava/lang/String; = "security_level"

.field private static final EXTRA_SERIAL:Ljava/lang/String; = "serial"

.field private static final GET_SERVICE:Ljava/lang/reflect/Method;

.field private static final KS2_SERVICE:Ljava/lang/String; = "android.system.keystore2.IKeystoreService/default"

.field private static final MANAGER_PACKAGE:Ljava/lang/String; = "com.ur.manager"

.field private static final METHOD_DELETE_KEY:Ljava/lang/String; = "delete_key"

.field private static final METHOD_GENERATE_KEY:Ljava/lang/String; = "generate_key"

.field private static final METHOD_POST_GET_KEY_ENTRY:Ljava/lang/String; = "post_get_key_entry"

.field private static final METHOD_PRE_GET_KEY_ENTRY:Ljava/lang/String; = "pre_get_key_entry"

.field private static final PROVIDER_AUTHORITY:Ljava/lang/String; = "com.ur.manager.bridge"

.field private static final TAG:Ljava/lang/String; = "UrFrameworkBridge"

.field private static final WAIT_FOR_SERVICE:Ljava/lang/reflect/Method;


# direct methods
.method static constructor <clinit>()V
    .registers 2

    .line 67
    const-string v0, "currentApplication"

    const-string v1, "android.app.ActivityThread"

    invoke-static {v1, v0}, Lcom/ur/manager/UrFrameworkBridge;->getStaticMethod(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/reflect/Method;

    move-result-object v0

    sput-object v0, Lcom/ur/manager/UrFrameworkBridge;->CURRENT_APP:Ljava/lang/reflect/Method;

    .line 68
    const-string v0, "currentActivityThread"

    invoke-static {v1, v0}, Lcom/ur/manager/UrFrameworkBridge;->getStaticMethod(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/reflect/Method;

    move-result-object v0

    sput-object v0, Lcom/ur/manager/UrFrameworkBridge;->CURRENT_THREAD:Ljava/lang/reflect/Method;

    .line 69
    const-string v0, "currentPackageName"

    invoke-static {v1, v0}, Lcom/ur/manager/UrFrameworkBridge;->getStaticMethod(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/reflect/Method;

    move-result-object v0

    sput-object v0, Lcom/ur/manager/UrFrameworkBridge;->CURRENT_PACKAGE:Ljava/lang/reflect/Method;

    .line 70
    const-string v0, "waitForService"

    invoke-static {v0}, Lcom/ur/manager/UrFrameworkBridge;->getServiceMethod(Ljava/lang/String;)Ljava/lang/reflect/Method;

    move-result-object v0

    sput-object v0, Lcom/ur/manager/UrFrameworkBridge;->WAIT_FOR_SERVICE:Ljava/lang/reflect/Method;

    .line 71
    const-string v0, "getService"

    invoke-static {v0}, Lcom/ur/manager/UrFrameworkBridge;->getServiceMethod(Ljava/lang/String;)Ljava/lang/reflect/Method;

    move-result-object v0

    sput-object v0, Lcom/ur/manager/UrFrameworkBridge;->GET_SERVICE:Ljava/lang/reflect/Method;

    return-void
.end method

.method private constructor <init>()V
    .registers 1

    .line 111
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method private static acquireProvider(Ljava/lang/Object;Landroid/app/Application;)Ljava/lang/Object;
    .registers 8
    .annotation system Ldalvik/annotation/Throws;
        value = {
            Ljava/lang/Exception;
        }
    .end annotation

    .line 381
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v0

    const/4 v1, 0x4

    new-array v1, v1, [Ljava/lang/Class;

    const-class v2, Landroid/content/Context;

    const/4 v3, 0x0

    aput-object v2, v1, v3

    const-class v2, Ljava/lang/String;

    const/4 v4, 0x1

    aput-object v2, v1, v4

    const/4 v2, 0x2

    sget-object v5, Ljava/lang/Integer;->TYPE:Ljava/lang/Class;

    aput-object v5, v1, v2

    const/4 v2, 0x3

    sget-object v5, Ljava/lang/Boolean;->TYPE:Ljava/lang/Class;

    aput-object v5, v1, v2

    const-string v2, "acquireProvider"

    invoke-virtual {v0, v2, v1}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v0

    .line 382
    invoke-virtual {v0, v4}, Ljava/lang/reflect/Method;->setAccessible(Z)V

    .line 383
    invoke-static {v3}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    sget-object v2, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    const-string v3, "com.ur.manager.bridge"

    filled-new-array {p1, v3, v1, v2}, [Ljava/lang/Object;

    move-result-object p1

    invoke-virtual {v0, p0, p1}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method private static buildAuthorizations(Landroid/os/Bundle;I)[Landroid/system/keystore2/Authorization;
    .registers 9

    .line 277
    new-instance v0, Ljava/util/ArrayList;

    invoke-direct {v0}, Ljava/util/ArrayList;-><init>()V

    .line 278
    const-string v1, "purposes"

    invoke-virtual {p0, v1}, Landroid/os/Bundle;->getIntArray(Ljava/lang/String;)[I

    move-result-object v1

    const/4 v2, 0x0

    if-eqz v1, :cond_25

    .line 280
    array-length v3, v1

    move v4, v2

    :goto_10
    if-ge v4, v3, :cond_25

    aget v5, v1, v4

    const v6, 0x20000001

    .line 281
    invoke-static {v5}, Landroid/hardware/security/keymint/KeyParameterValue;->keyPurpose(I)Landroid/hardware/security/keymint/KeyParameterValue;

    move-result-object v5

    invoke-static {v6, v5, p1}, Lcom/ur/manager/UrFrameworkBridge;->newAuthorization(ILandroid/hardware/security/keymint/KeyParameterValue;I)Landroid/system/keystore2/Authorization;

    move-result-object v5

    invoke-virtual {v0, v5}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    add-int/lit8 v4, v4, 0x1

    goto :goto_10

    .line 284
    :cond_25
    const-string v1, "digests"

    invoke-virtual {p0, v1}, Landroid/os/Bundle;->getIntArray(Ljava/lang/String;)[I

    move-result-object v1

    if-eqz v1, :cond_44

    .line 286
    array-length v3, v1

    move v4, v2

    :goto_2f
    if-ge v4, v3, :cond_44

    aget v5, v1, v4

    const v6, 0x20000005

    .line 287
    invoke-static {v5}, Landroid/hardware/security/keymint/KeyParameterValue;->digest(I)Landroid/hardware/security/keymint/KeyParameterValue;

    move-result-object v5

    invoke-static {v6, v5, p1}, Lcom/ur/manager/UrFrameworkBridge;->newAuthorization(ILandroid/hardware/security/keymint/KeyParameterValue;I)Landroid/system/keystore2/Authorization;

    move-result-object v5

    invoke-virtual {v0, v5}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    add-int/lit8 v4, v4, 0x1

    goto :goto_2f

    .line 290
    :cond_44
    const-string v1, "algorithm"

    invoke-virtual {p0, v1, v2}, Landroid/os/Bundle;->getInt(Ljava/lang/String;I)I

    move-result v1

    invoke-static {v1}, Landroid/hardware/security/keymint/KeyParameterValue;->algorithm(I)Landroid/hardware/security/keymint/KeyParameterValue;

    move-result-object v1

    const v3, 0x10000002

    invoke-static {v3, v1, p1}, Lcom/ur/manager/UrFrameworkBridge;->newAuthorization(ILandroid/hardware/security/keymint/KeyParameterValue;I)Landroid/system/keystore2/Authorization;

    move-result-object v1

    invoke-virtual {v0, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    .line 291
    const-string v1, "key_size"

    invoke-virtual {p0, v1, v2}, Landroid/os/Bundle;->getInt(Ljava/lang/String;I)I

    move-result v1

    invoke-static {v1}, Landroid/hardware/security/keymint/KeyParameterValue;->integer(I)Landroid/hardware/security/keymint/KeyParameterValue;

    move-result-object v1

    const v3, 0x30000003

    invoke-static {v3, v1, p1}, Lcom/ur/manager/UrFrameworkBridge;->newAuthorization(ILandroid/hardware/security/keymint/KeyParameterValue;I)Landroid/system/keystore2/Authorization;

    move-result-object v1

    invoke-virtual {v0, v1}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    .line 292
    const-string v1, "ec_curve"

    invoke-virtual {p0, v1, v2}, Landroid/os/Bundle;->getInt(Ljava/lang/String;I)I

    move-result p0

    invoke-static {p0}, Landroid/hardware/security/keymint/KeyParameterValue;->ecCurve(I)Landroid/hardware/security/keymint/KeyParameterValue;

    move-result-object p0

    const v1, 0x1000000a

    invoke-static {v1, p0, p1}, Lcom/ur/manager/UrFrameworkBridge;->newAuthorization(ILandroid/hardware/security/keymint/KeyParameterValue;I)Landroid/system/keystore2/Authorization;

    move-result-object p0

    invoke-virtual {v0, p0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    const p0, 0x700001f7

    const/4 v1, 0x1

    .line 293
    invoke-static {v1}, Landroid/hardware/security/keymint/KeyParameterValue;->boolValue(Z)Landroid/hardware/security/keymint/KeyParameterValue;

    move-result-object v1

    invoke-static {p0, v1, p1}, Lcom/ur/manager/UrFrameworkBridge;->newAuthorization(ILandroid/hardware/security/keymint/KeyParameterValue;I)Landroid/system/keystore2/Authorization;

    move-result-object p0

    invoke-virtual {v0, p0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    .line 294
    new-array p0, v2, [Landroid/system/keystore2/Authorization;

    invoke-virtual {v0, p0}, Ljava/util/ArrayList;->toArray([Ljava/lang/Object;)[Ljava/lang/Object;

    move-result-object p0

    check-cast p0, [Landroid/system/keystore2/Authorization;

    return-object p0
.end method

.method private static buildMetadata(Landroid/system/keystore2/KeyDescriptor;Landroid/os/Bundle;)Landroid/system/keystore2/KeyMetadata;
    .registers 4

    .line 267
    new-instance v0, Landroid/system/keystore2/KeyMetadata;

    invoke-direct {v0}, Landroid/system/keystore2/KeyMetadata;-><init>()V

    .line 268
    invoke-static {p0}, Lcom/ur/manager/UrFrameworkBridge;->cloneDescriptor(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyDescriptor;

    move-result-object p0

    iput-object p0, v0, Landroid/system/keystore2/KeyMetadata;->key:Landroid/system/keystore2/KeyDescriptor;

    .line 269
    const-string p0, "security_level"

    const/4 v1, 0x1

    invoke-virtual {p1, p0, v1}, Landroid/os/Bundle;->getInt(Ljava/lang/String;I)I

    move-result p0

    iput p0, v0, Landroid/system/keystore2/KeyMetadata;->keySecurityLevel:I

    .line 270
    const-string p0, "certificate"

    invoke-virtual {p1, p0}, Landroid/os/Bundle;->getByteArray(Ljava/lang/String;)[B

    move-result-object p0

    iput-object p0, v0, Landroid/system/keystore2/KeyMetadata;->certificate:[B

    .line 271
    const-string p0, "certificate_chain"

    invoke-virtual {p1, p0}, Landroid/os/Bundle;->getByteArray(Ljava/lang/String;)[B

    move-result-object p0

    iput-object p0, v0, Landroid/system/keystore2/KeyMetadata;->certificateChain:[B

    .line 272
    iget p0, v0, Landroid/system/keystore2/KeyMetadata;->keySecurityLevel:I

    invoke-static {p1, p0}, Lcom/ur/manager/UrFrameworkBridge;->buildAuthorizations(Landroid/os/Bundle;I)[Landroid/system/keystore2/Authorization;

    move-result-object p0

    iput-object p0, v0, Landroid/system/keystore2/KeyMetadata;->authorizations:[Landroid/system/keystore2/Authorization;

    return-object v0
.end method

.method private static callBridge(Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;
    .registers 12

    const-string v0, "Bridge call failed: "

    const-string v1, "Failed to acquire provider for "

    .line 332
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->currentApplication()Landroid/app/Application;

    move-result-object v2

    .line 333
    const-string v3, "UrFrameworkBridge"

    const/4 v4, 0x0

    if-nez v2, :cond_1f

    .line 334
    new-instance p1, Ljava/lang/StringBuilder;

    const-string v0, "No current application for method "

    invoke-direct {p1, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v3, p0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I

    return-object v4

    .line 337
    :cond_1f
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->currentActivityThread()Ljava/lang/Object;

    move-result-object v5

    if-nez v5, :cond_37

    .line 339
    new-instance p1, Ljava/lang/StringBuilder;

    const-string v0, "No current ActivityThread for method "

    invoke-direct {p1, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v3, p0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I

    return-object v4

    .line 343
    :cond_37
    :try_start_37
    invoke-static {v5, v2}, Lcom/ur/manager/UrFrameworkBridge;->acquireProvider(Ljava/lang/Object;Landroid/app/Application;)Ljava/lang/Object;

    move-result-object v2
    :try_end_3b
    .catchall {:try_start_37 .. :try_end_3b} :catchall_bf

    if-nez v2, :cond_51

    .line 346
    :try_start_3d
    new-instance p1, Ljava/lang/StringBuilder;

    invoke-direct {p1, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->safePackageName()Ljava/lang/String;

    move-result-object v1

    invoke-virtual {p1, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {v3, p1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I

    return-object v4

    .line 349
    :cond_51
    const-string v1, "android.content.IContentProvider"

    invoke-static {v1}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v1

    const-string v6, "call"

    const/4 v7, 0x5

    new-array v7, v7, [Ljava/lang/Class;

    const-class v8, Landroid/content/AttributionSource;

    const/4 v9, 0x0

    aput-object v8, v7, v9

    const-class v8, Ljava/lang/String;

    const/4 v9, 0x1

    aput-object v8, v7, v9

    const-class v8, Ljava/lang/String;

    const/4 v9, 0x2

    aput-object v8, v7, v9

    const-class v8, Ljava/lang/String;

    const/4 v9, 0x3

    aput-object v8, v7, v9

    const-class v8, Landroid/os/Bundle;

    const/4 v9, 0x4

    aput-object v8, v7, v9

    invoke-virtual {v1, v6, v7}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v1

    new-instance v6, Landroid/content/AttributionSource$Builder;

    invoke-static {}, Landroid/os/Process;->myUid()I

    move-result v7

    invoke-direct {v6, v7}, Landroid/content/AttributionSource$Builder;-><init>(I)V

    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->safePackageName()Ljava/lang/String;

    move-result-object v7

    invoke-virtual {v6, v7}, Landroid/content/AttributionSource$Builder;->setPackageName(Ljava/lang/String;)Landroid/content/AttributionSource$Builder;

    move-result-object v6

    invoke-virtual {v6}, Landroid/content/AttributionSource$Builder;->build()Landroid/content/AttributionSource;

    move-result-object v6

    const-string v7, "com.ur.manager.bridge"

    filled-new-array {v6, v7, p0, v4, p1}, [Ljava/lang/Object;

    move-result-object p1

    invoke-virtual {v1, v2, p1}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p1

    check-cast p1, Landroid/os/Bundle;

    if-eqz p1, :cond_a5

    .line 351
    const-class v1, Lcom/ur/manager/UrFrameworkBridge;

    invoke-virtual {v1}, Ljava/lang/Class;->getClassLoader()Ljava/lang/ClassLoader;

    move-result-object v1

    invoke-virtual {p1, v1}, Landroid/os/Bundle;->setClassLoader(Ljava/lang/ClassLoader;)V
    :try_end_a5
    .catchall {:try_start_3d .. :try_end_a5} :catchall_a6

    :cond_a5
    invoke-static {v5, v2}, Lcom/ur/manager/UrFrameworkBridge;->releaseProvider(Ljava/lang/Object;Ljava/lang/Object;)V

    return-object p1

    :catchall_a6
    move-exception p1

    .line 357
    :try_start_a7
    new-instance v1, Ljava/lang/StringBuilder;

    invoke-direct {v1, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v1

    invoke-static {v3, v1, p1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I
    :try_end_b6
    .catchall {:try_start_a7 .. :try_end_b6} :catchall_ba

    .line 360
    :try_start_b6
    invoke-static {v5, v2}, Lcom/ur/manager/UrFrameworkBridge;->releaseProvider(Ljava/lang/Object;Ljava/lang/Object;)V

    return-object v4

    :catchall_ba
    move-exception p1

    invoke-static {v5, v2}, Lcom/ur/manager/UrFrameworkBridge;->releaseProvider(Ljava/lang/Object;Ljava/lang/Object;)V

    .line 361
    throw p1
    :try_end_bf
    .catchall {:try_start_b6 .. :try_end_bf} :catchall_bf

    :catchall_bf
    move-exception p1

    .line 365
    new-instance v1, Ljava/lang/StringBuilder;

    invoke-direct {v1, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, p0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v3, p0, p1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-object v4
.end method

.method private static cloneDescriptor(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyDescriptor;
    .registers 4

    .line 308
    new-instance v0, Landroid/system/keystore2/KeyDescriptor;

    invoke-direct {v0}, Landroid/system/keystore2/KeyDescriptor;-><init>()V

    if-eqz p0, :cond_17

    .line 310
    iget-object v1, p0, Landroid/system/keystore2/KeyDescriptor;->alias:Ljava/lang/String;

    iput-object v1, v0, Landroid/system/keystore2/KeyDescriptor;->alias:Ljava/lang/String;

    .line 311
    iget v1, p0, Landroid/system/keystore2/KeyDescriptor;->domain:I

    iput v1, v0, Landroid/system/keystore2/KeyDescriptor;->domain:I

    .line 312
    iget-wide v1, p0, Landroid/system/keystore2/KeyDescriptor;->nspace:J

    iput-wide v1, v0, Landroid/system/keystore2/KeyDescriptor;->nspace:J

    .line 313
    iget-object p0, p0, Landroid/system/keystore2/KeyDescriptor;->blob:[B

    iput-object p0, v0, Landroid/system/keystore2/KeyDescriptor;->blob:[B

    :cond_17
    return-object v0
.end method

.method private static currentActivityThread()Ljava/lang/Object;
    .registers 2

    const/4 v0, 0x0

    .line 372
    :try_start_1
    sget-object v1, Lcom/ur/manager/UrFrameworkBridge;->CURRENT_THREAD:Ljava/lang/reflect/Method;

    if-eqz v1, :cond_9

    .line 373
    invoke-virtual {v1, v0, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0
    :try_end_9
    .catchall {:try_start_1 .. :try_end_9} :catchall_9

    :catchall_9
    :cond_9
    return-object v0
.end method

.method private static currentApplication()Landroid/app/Application;
    .registers 3

    const/4 v0, 0x0

    .line 453
    :try_start_1
    sget-object v1, Lcom/ur/manager/UrFrameworkBridge;->CURRENT_APP:Ljava/lang/reflect/Method;

    if-eqz v1, :cond_a

    invoke-virtual {v1, v0, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    goto :goto_b

    :cond_a
    move-object v1, v0

    .line 454
    :goto_b
    instance-of v2, v1, Landroid/app/Application;

    if-eqz v2, :cond_12

    .line 455
    check-cast v1, Landroid/app/Application;
    :try_end_11
    .catchall {:try_start_1 .. :try_end_11} :catchall_12

    return-object v1

    :catchall_12
    :cond_12
    return-object v0
.end method

.method private static currentPackageName()Ljava/lang/String;
    .registers 3

    const/4 v0, 0x0

    .line 436
    :try_start_1
    sget-object v1, Lcom/ur/manager/UrFrameworkBridge;->CURRENT_PACKAGE:Ljava/lang/reflect/Method;

    if-eqz v1, :cond_10

    .line 437
    invoke-virtual {v1, v0, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    .line 438
    instance-of v2, v1, Ljava/lang/String;

    if-eqz v2, :cond_10

    .line 439
    check-cast v1, Ljava/lang/String;
    :try_end_f
    .catchall {:try_start_1 .. :try_end_f} :catchall_10

    return-object v1

    .line 444
    :catchall_10
    :cond_10
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->currentApplication()Landroid/app/Application;

    move-result-object v1

    if-eqz v1, :cond_1a

    .line 446
    invoke-virtual {v1}, Landroid/app/Application;->getPackageName()Ljava/lang/String;

    move-result-object v0

    :cond_1a
    return-object v0
.end method

.method public static deleteKey(Landroid/system/keystore2/KeyDescriptor;)Z
    .registers 3

    .line 176
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->shouldBypass()Z

    move-result v0

    const/4 v1, 0x0

    if-eqz v0, :cond_8

    return v1

    :cond_8
    if-eqz p0, :cond_13

    .line 179
    iget-object v0, p0, Landroid/system/keystore2/KeyDescriptor;->alias:Ljava/lang/String;

    invoke-static {v0}, Lcom/ur/manager/UrFrameworkBridge;->shouldBypassGmsAlias(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_13

    return v1

    .line 182
    :cond_13
    new-instance v0, Landroid/os/Bundle;

    invoke-direct {v0}, Landroid/os/Bundle;-><init>()V

    .line 183
    invoke-static {v0, p0, v1}, Lcom/ur/manager/UrFrameworkBridge;->putDescriptor(Landroid/os/Bundle;Landroid/system/keystore2/KeyDescriptor;Z)V

    .line 184
    const-string p0, "delete_key"

    invoke-static {p0, v0}, Lcom/ur/manager/UrFrameworkBridge;->callBridge(Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;

    move-result-object p0

    if-eqz p0, :cond_2a

    .line 186
    const-string v0, "intercepted"

    invoke-virtual {p0, v0, v1}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z

    move-result p0

    return p0

    :cond_2a
    return v1
.end method

.method private static getKeystoreBinder()Landroid/os/IBinder;
    .registers 7
    .annotation system Ldalvik/annotation/Throws;
        value = {
            Ljava/lang/Exception;
        }
    .end annotation

    .line 412
    const-string v0, "android.os.ServiceManager"

    invoke-static {v0}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v0

    .line 413
    sget-object v1, Lcom/ur/manager/UrFrameworkBridge;->WAIT_FOR_SERVICE:Ljava/lang/reflect/Method;

    const-string v2, "android.system.keystore2.IKeystoreService/default"

    const/4 v3, 0x0

    if-eqz v1, :cond_18

    .line 414
    filled-new-array {v2}, [Ljava/lang/Object;

    move-result-object v0

    invoke-virtual {v1, v3, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/os/IBinder;

    return-object v0

    .line 416
    :cond_18
    sget-object v1, Lcom/ur/manager/UrFrameworkBridge;->GET_SERVICE:Ljava/lang/reflect/Method;

    if-eqz v1, :cond_27

    .line 417
    filled-new-array {v2}, [Ljava/lang/Object;

    move-result-object v0

    invoke-virtual {v1, v3, v0}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/os/IBinder;

    return-object v0

    :cond_27
    const/4 v1, 0x1

    .line 419
    new-array v4, v1, [Ljava/lang/Class;

    const/4 v5, 0x0

    const-class v6, Ljava/lang/String;

    aput-object v6, v4, v5

    const-string v5, "getService"

    invoke-virtual {v0, v5, v4}, Ljava/lang/Class;->getDeclaredMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v0

    .line 420
    invoke-virtual {v0, v1}, Ljava/lang/reflect/Method;->setAccessible(Z)V

    .line 421
    filled-new-array {v2}, [Ljava/lang/Object;

    move-result-object v1

    invoke-virtual {v0, v3, v1}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/os/IBinder;

    return-object v0
.end method

.method private static getSecurityLevelInterface(I)Landroid/system/keystore2/IKeystoreSecurityLevel;
    .registers 3

    const/4 v0, 0x0

    .line 401
    :try_start_1
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->getKeystoreBinder()Landroid/os/IBinder;

    move-result-object v1

    if-eqz v1, :cond_13

    .line 402
    invoke-static {v1}, Landroid/system/keystore2/IKeystoreService$Stub;->asInterface(Landroid/os/IBinder;)Landroid/system/keystore2/IKeystoreService;

    move-result-object v1

    if-nez v1, :cond_e

    goto :goto_13

    .line 405
    :cond_e
    invoke-interface {v1, p0}, Landroid/system/keystore2/IKeystoreService;->getSecurityLevel(I)Landroid/system/keystore2/IKeystoreSecurityLevel;

    move-result-object p0
    :try_end_12
    .catchall {:try_start_1 .. :try_end_12} :catchall_13

    return-object p0

    :catchall_13
    :cond_13
    :goto_13
    return-object v0
.end method

.method private static getServiceMethod(Ljava/lang/String;)Ljava/lang/reflect/Method;
    .registers 6

    .line 475
    :try_start_0
    const-string v0, "android.os.ServiceManager"

    invoke-static {v0}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v0

    const/4 v1, 0x1

    new-array v2, v1, [Ljava/lang/Class;

    const-class v3, Ljava/lang/String;

    const/4 v4, 0x0

    aput-object v3, v2, v4

    invoke-virtual {v0, p0, v2}, Ljava/lang/Class;->getDeclaredMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object p0

    .line 476
    invoke-virtual {p0, v1}, Ljava/lang/reflect/Method;->setAccessible(Z)V
    :try_end_15
    .catchall {:try_start_0 .. :try_end_15} :catchall_16

    return-object p0

    :catchall_16
    const/4 p0, 0x0

    return-object p0
.end method

.method private static getStaticMethod(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/reflect/Method;
    .registers 4

    const/4 v0, 0x0

    .line 465
    :try_start_1
    invoke-static {p0}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object p0

    const/4 v1, 0x0

    new-array v1, v1, [Ljava/lang/Class;

    invoke-virtual {p0, p1, v0}, Ljava/lang/Class;->getDeclaredMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object p0

    const/4 p1, 0x1

    .line 466
    invoke-virtual {p0, p1}, Ljava/lang/reflect/Method;->setAccessible(Z)V
    :try_end_10
    .catchall {:try_start_1 .. :try_end_10} :catchall_11

    return-object p0

    :catchall_11
    return-object v0
.end method

.method private static isGooglePlayServicesPackage(Ljava/lang/String;)Z
    .registers 2

    if-nez p0, :cond_4

    const/4 p0, 0x0

    return p0

    .line 77
    :cond_4
    const-string v0, "com.google.android.gms"

    invoke-virtual {p0, v0}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z

    move-result p0

    return p0
.end method

.method private static isSensitiveGmsStorageAlias(Ljava/lang/String;)Z
    .registers 3

    const/4 v0, 0x0

    if-nez p0, :cond_4

    return v0

    .line 84
    :cond_4
    invoke-virtual {p0}, Ljava/lang/String;->toLowerCase()Ljava/lang/String;

    move-result-object p0

    .line 85
    const-string v1, "session_key"

    invoke-virtual {p0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v1

    if-nez v1, :cond_52

    const-string v1, "storage_key"

    invoke-virtual {p0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v1

    if-nez v1, :cond_52

    const-string v1, "master_key"

    invoke-virtual {p0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v1

    if-nez v1, :cond_52

    const-string v1, "stdidappkey"

    invoke-virtual {p0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v1

    if-nez v1, :cond_52

    const-string v1, "pki_sdk_"

    invoke-virtual {p0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v1

    if-nez v1, :cond_52

    const-string v1, "nearby_presence_"

    invoke-virtual {p0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v1

    if-nez v1, :cond_52

    const-string v1, "familiar_env_key"

    invoke-virtual {p0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v1

    if-nez v1, :cond_52

    const-string v1, "recoverablekeystore/"

    invoke-virtual {p0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result v1

    if-nez v1, :cond_52

    const-string v1, "_androidx_security_master_key_"

    invoke-virtual {p0, v1}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z

    move-result p0

    if-eqz p0, :cond_51

    goto :goto_52

    :cond_51
    return v0

    :cond_52
    :goto_52
    const/4 p0, 0x1

    return p0
.end method

.method public static maybeGenerateKey(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyDescriptor;Ljava/util/Collection;I[BI)Landroid/system/keystore2/KeyMetadata;
    .registers 10
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/system/keystore2/KeyDescriptor;",
            "Landroid/system/keystore2/KeyDescriptor;",
            "Ljava/util/Collection<",
            "Landroid/hardware/security/keymint/KeyParameter;",
            ">;I[BI)",
            "Landroid/system/keystore2/KeyMetadata;"
        }
    .end annotation

    .line 115
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->shouldBypass()Z

    move-result v0

    const/4 v1, 0x0

    if-eqz v0, :cond_8

    return-object v1

    :cond_8
    if-eqz p0, :cond_13

    .line 118
    iget-object v0, p0, Landroid/system/keystore2/KeyDescriptor;->alias:Ljava/lang/String;

    invoke-static {v0}, Lcom/ur/manager/UrFrameworkBridge;->shouldBypassGmsAlias(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_13

    return-object v1

    .line 121
    :cond_13
    new-instance v0, Landroid/os/Bundle;

    invoke-direct {v0}, Landroid/os/Bundle;-><init>()V

    const/4 v2, 0x0

    .line 122
    invoke-static {v0, p0, v2}, Lcom/ur/manager/UrFrameworkBridge;->putDescriptor(Landroid/os/Bundle;Landroid/system/keystore2/KeyDescriptor;Z)V

    const/4 v3, 0x1

    .line 123
    invoke-static {v0, p1, v3}, Lcom/ur/manager/UrFrameworkBridge;->putDescriptor(Landroid/os/Bundle;Landroid/system/keystore2/KeyDescriptor;Z)V

    .line 124
    const-string p1, "flags"

    invoke-virtual {v0, p1, p3}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V

    .line 125
    const-string p1, "entropy"

    invoke-virtual {v0, p1, p4}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    .line 126
    const-string p1, "security_level"

    invoke-virtual {v0, p1, p5}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V

    .line 127
    invoke-static {v0, p2}, Lcom/ur/manager/UrFrameworkBridge;->serializeArgs(Landroid/os/Bundle;Ljava/util/Collection;)V

    .line 128
    const-string p1, "generate_key"

    invoke-static {p1, v0}, Lcom/ur/manager/UrFrameworkBridge;->callBridge(Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;

    move-result-object p1

    if-eqz p1, :cond_48

    .line 129
    const-string p2, "intercepted"

    invoke-virtual {p1, p2, v2}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z

    move-result p2

    if-nez p2, :cond_43

    goto :goto_48

    .line 132
    :cond_43
    invoke-static {p0, p1}, Lcom/ur/manager/UrFrameworkBridge;->buildMetadata(Landroid/system/keystore2/KeyDescriptor;Landroid/os/Bundle;)Landroid/system/keystore2/KeyMetadata;

    move-result-object p0

    return-object p0

    :cond_48
    :goto_48
    return-object v1
.end method

.method public static maybePatchCertificate(Ljava/lang/String;[B[B)[B
    .registers 3

    return-object p1
.end method

.method public static maybePatchCertificateChain(Ljava/lang/String;[B[B)[B
    .registers 3

    return-object p2
.end method

.method public static maybePatchKeyEntryResponse(Ljava/lang/String;Landroid/system/keystore2/KeyEntryResponse;)Landroid/system/keystore2/KeyEntryResponse;
    .registers 2

    return-object p1
.end method

.method public static maybeSwapLoadedKey(Ljava/lang/String;Ljava/security/Key;)Ljava/security/Key;
    .registers 2

    return-object p1
.end method

.method private static newAuthorization(ILandroid/hardware/security/keymint/KeyParameterValue;I)Landroid/system/keystore2/Authorization;
    .registers 5

    .line 298
    new-instance v0, Landroid/system/keystore2/Authorization;

    invoke-direct {v0}, Landroid/system/keystore2/Authorization;-><init>()V

    .line 299
    new-instance v1, Landroid/hardware/security/keymint/KeyParameter;

    invoke-direct {v1}, Landroid/hardware/security/keymint/KeyParameter;-><init>()V

    .line 300
    iput p0, v1, Landroid/hardware/security/keymint/KeyParameter;->tag:I

    .line 301
    iput-object p1, v1, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    .line 302
    iput-object v1, v0, Landroid/system/keystore2/Authorization;->keyParameter:Landroid/hardware/security/keymint/KeyParameter;

    .line 303
    iput p2, v0, Landroid/system/keystore2/Authorization;->securityLevel:I

    return-object v0
.end method

.method public static postGetKeyEntry(Landroid/system/keystore2/KeyDescriptor;Landroid/system/keystore2/KeyEntryResponse;)Landroid/system/keystore2/KeyEntryResponse;
    .registers 6

    if-eqz p1, :cond_5a

    .line 156
    iget-object v0, p1, Landroid/system/keystore2/KeyEntryResponse;->metadata:Landroid/system/keystore2/KeyMetadata;

    if-eqz v0, :cond_5a

    iget-object v0, p1, Landroid/system/keystore2/KeyEntryResponse;->metadata:Landroid/system/keystore2/KeyMetadata;

    iget-object v0, v0, Landroid/system/keystore2/KeyMetadata;->certificate:[B

    if-eqz v0, :cond_5a

    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->shouldBypass()Z

    move-result v0

    if-eqz v0, :cond_13

    goto :goto_5a

    :cond_13
    if-eqz p0, :cond_1e

    .line 159
    iget-object v0, p0, Landroid/system/keystore2/KeyDescriptor;->alias:Ljava/lang/String;

    invoke-static {v0}, Lcom/ur/manager/UrFrameworkBridge;->shouldBypassGmsAlias(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_1e

    goto :goto_5a

    .line 162
    :cond_1e
    new-instance v0, Landroid/os/Bundle;

    invoke-direct {v0}, Landroid/os/Bundle;-><init>()V

    const/4 v1, 0x0

    .line 163
    invoke-static {v0, p0, v1}, Lcom/ur/manager/UrFrameworkBridge;->putDescriptor(Landroid/os/Bundle;Landroid/system/keystore2/KeyDescriptor;Z)V

    .line 164
    iget-object p0, p1, Landroid/system/keystore2/KeyEntryResponse;->metadata:Landroid/system/keystore2/KeyMetadata;

    iget-object p0, p0, Landroid/system/keystore2/KeyMetadata;->certificate:[B

    const-string v2, "certificate"

    invoke-virtual {v0, v2, p0}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    .line 165
    iget-object p0, p1, Landroid/system/keystore2/KeyEntryResponse;->metadata:Landroid/system/keystore2/KeyMetadata;

    iget-object p0, p0, Landroid/system/keystore2/KeyMetadata;->certificateChain:[B

    const-string v3, "certificate_chain"

    invoke-virtual {v0, v3, p0}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    .line 166
    const-string p0, "post_get_key_entry"

    invoke-static {p0, v0}, Lcom/ur/manager/UrFrameworkBridge;->callBridge(Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;

    move-result-object p0

    if-eqz p0, :cond_5a

    .line 167
    const-string v0, "intercepted"

    invoke-virtual {p0, v0, v1}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z

    move-result v0

    if-nez v0, :cond_4a

    goto :goto_5a

    .line 170
    :cond_4a
    iget-object v0, p1, Landroid/system/keystore2/KeyEntryResponse;->metadata:Landroid/system/keystore2/KeyMetadata;

    invoke-virtual {p0, v2}, Landroid/os/Bundle;->getByteArray(Ljava/lang/String;)[B

    move-result-object v1

    iput-object v1, v0, Landroid/system/keystore2/KeyMetadata;->certificate:[B

    .line 171
    iget-object v0, p1, Landroid/system/keystore2/KeyEntryResponse;->metadata:Landroid/system/keystore2/KeyMetadata;

    invoke-virtual {p0, v3}, Landroid/os/Bundle;->getByteArray(Ljava/lang/String;)[B

    move-result-object p0

    iput-object p0, v0, Landroid/system/keystore2/KeyMetadata;->certificateChain:[B

    :cond_5a
    :goto_5a
    return-object p1
.end method

.method public static preGetKeyEntry(Landroid/system/keystore2/KeyDescriptor;)Landroid/system/keystore2/KeyEntryResponse;
    .registers 5

    .line 136
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->shouldBypass()Z

    move-result v0

    const/4 v1, 0x0

    if-eqz v0, :cond_8

    return-object v1

    :cond_8
    if-eqz p0, :cond_13

    .line 139
    iget-object v0, p0, Landroid/system/keystore2/KeyDescriptor;->alias:Ljava/lang/String;

    invoke-static {v0}, Lcom/ur/manager/UrFrameworkBridge;->shouldBypassGmsAlias(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_13

    return-object v1

    .line 142
    :cond_13
    new-instance v0, Landroid/os/Bundle;

    invoke-direct {v0}, Landroid/os/Bundle;-><init>()V

    const/4 v2, 0x0

    .line 143
    invoke-static {v0, p0, v2}, Lcom/ur/manager/UrFrameworkBridge;->putDescriptor(Landroid/os/Bundle;Landroid/system/keystore2/KeyDescriptor;Z)V

    .line 144
    const-string v3, "pre_get_key_entry"

    invoke-static {v3, v0}, Lcom/ur/manager/UrFrameworkBridge;->callBridge(Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;

    move-result-object v0

    if-eqz v0, :cond_41

    .line 145
    const-string v3, "intercepted"

    invoke-virtual {v0, v3, v2}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;Z)Z

    move-result v2

    if-nez v2, :cond_2d

    goto :goto_41

    .line 148
    :cond_2d
    invoke-static {p0, v0}, Lcom/ur/manager/UrFrameworkBridge;->buildMetadata(Landroid/system/keystore2/KeyDescriptor;Landroid/os/Bundle;)Landroid/system/keystore2/KeyMetadata;

    move-result-object p0

    .line 149
    new-instance v0, Landroid/system/keystore2/KeyEntryResponse;

    invoke-direct {v0}, Landroid/system/keystore2/KeyEntryResponse;-><init>()V

    .line 150
    iput-object p0, v0, Landroid/system/keystore2/KeyEntryResponse;->metadata:Landroid/system/keystore2/KeyMetadata;

    .line 151
    iget p0, p0, Landroid/system/keystore2/KeyMetadata;->keySecurityLevel:I

    invoke-static {p0}, Lcom/ur/manager/UrFrameworkBridge;->getSecurityLevelInterface(I)Landroid/system/keystore2/IKeystoreSecurityLevel;

    move-result-object p0

    iput-object p0, v0, Landroid/system/keystore2/KeyEntryResponse;->iSecurityLevel:Landroid/system/keystore2/IKeystoreSecurityLevel;

    return-object v0

    :cond_41
    :goto_41
    return-object v1
.end method

.method private static putDescriptor(Landroid/os/Bundle;Landroid/system/keystore2/KeyDescriptor;Z)V
    .registers 6

    if-nez p1, :cond_3

    return-void

    :cond_3
    if-eqz p2, :cond_8

    .line 322
    const-string v0, "attest_alias"

    goto :goto_a

    :cond_8
    const-string v0, "alias"

    :goto_a
    if-eqz p2, :cond_f

    .line 323
    const-string v1, "attest_domain"

    goto :goto_11

    :cond_f
    const-string v1, "domain"

    :goto_11
    if-eqz p2, :cond_16

    .line 324
    const-string p2, "attest_namespace"

    goto :goto_18

    :cond_16
    const-string p2, "namespace"

    .line 325
    :goto_18
    iget-object v2, p1, Landroid/system/keystore2/KeyDescriptor;->alias:Ljava/lang/String;

    invoke-virtual {p0, v0, v2}, Landroid/os/Bundle;->putString(Ljava/lang/String;Ljava/lang/String;)V

    .line 326
    iget v0, p1, Landroid/system/keystore2/KeyDescriptor;->domain:I

    invoke-virtual {p0, v1, v0}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V

    .line 327
    iget-wide v0, p1, Landroid/system/keystore2/KeyDescriptor;->nspace:J

    invoke-virtual {p0, p2, v0, v1}, Landroid/os/Bundle;->putLong(Ljava/lang/String;J)V

    return-void
.end method

.method private static releaseProvider(Ljava/lang/Object;Ljava/lang/Object;)V
    .registers 7

    if-eqz p0, :cond_2c

    if-nez p1, :cond_5

    goto :goto_2c

    .line 391
    :cond_5
    :try_start_5
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v0

    const-string v1, "releaseProvider"

    const/4 v2, 0x2

    new-array v2, v2, [Ljava/lang/Class;

    const-string v3, "android.content.IContentProvider"

    invoke-static {v3}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v3

    const/4 v4, 0x0

    aput-object v3, v2, v4

    sget-object v3, Ljava/lang/Boolean;->TYPE:Ljava/lang/Class;

    const/4 v4, 0x1

    aput-object v3, v2, v4

    invoke-virtual {v0, v1, v2}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v0

    .line 392
    invoke-virtual {v0, v4}, Ljava/lang/reflect/Method;->setAccessible(Z)V

    .line 393
    sget-object v1, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    filled-new-array {p1, v1}, [Ljava/lang/Object;

    move-result-object p1

    invoke-virtual {v0, p0, p1}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;
    :try_end_2c
    .catchall {:try_start_5 .. :try_end_2c} :catchall_2c

    :catchall_2c
    :cond_2c
    :goto_2c
    return-void
.end method

.method private static safePackageName()Ljava/lang/String;
    .registers 1

    .line 430
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->currentPackageName()Ljava/lang/String;

    move-result-object v0

    if-eqz v0, :cond_7

    return-object v0

    .line 431
    :cond_7
    const-string v0, "android"

    return-object v0
.end method

.method private static serializeArgs(Landroid/os/Bundle;Ljava/util/Collection;)V
    .registers 7
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/os/Bundle;",
            "Ljava/util/Collection<",
            "Landroid/hardware/security/keymint/KeyParameter;",
            ">;)V"
        }
    .end annotation

    .line 192
    new-instance v0, Ljava/util/ArrayList;

    invoke-direct {v0}, Ljava/util/ArrayList;-><init>()V

    .line 193
    new-instance v1, Ljava/util/ArrayList;

    invoke-direct {v1}, Ljava/util/ArrayList;-><init>()V

    if-eqz p1, :cond_136

    .line 195
    invoke-interface {p1}, Ljava/util/Collection;->iterator()Ljava/util/Iterator;

    move-result-object p1

    :cond_10
    :goto_10
    invoke-interface {p1}, Ljava/util/Iterator;->hasNext()Z

    move-result v2

    if-eqz v2, :cond_136

    invoke-interface {p1}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Landroid/hardware/security/keymint/KeyParameter;

    if-eqz v2, :cond_10

    .line 196
    iget-object v3, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    if-eqz v3, :cond_10

    .line 197
    iget v3, v2, Landroid/hardware/security/keymint/KeyParameter;->tag:I

    sparse-switch v3, :sswitch_data_14a

    packed-switch v3, :pswitch_data_174

    packed-switch v3, :pswitch_data_188

    goto :goto_10

    .line 256
    :pswitch_2e  #0x600003f1
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getDateTime()J

    move-result-wide v2

    const-string v4, "certificate_not_after"

    invoke-virtual {p0, v4, v2, v3}, Landroid/os/Bundle;->putLong(Ljava/lang/String;J)V

    goto :goto_10

    .line 253
    :pswitch_3a  #0x600003f0
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getDateTime()J

    move-result-wide v2

    const-string v4, "certificate_not_before"

    invoke-virtual {p0, v4, v2, v3}, Landroid/os/Bundle;->putLong(Ljava/lang/String;J)V

    goto :goto_10

    .line 226
    :pswitch_46  #0x900002cd
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "model"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto :goto_10

    .line 223
    :pswitch_52  #0x900002cc
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "manufacturer"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto :goto_10

    .line 220
    :pswitch_5e  #0x900002cb
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "meid"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto :goto_10

    .line 217
    :pswitch_6a  #0x900002ca
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "imei"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto :goto_10

    .line 214
    :pswitch_76  #0x900002c9
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "serial"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto :goto_10

    .line 211
    :pswitch_82  #0x900002c8
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "product"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto :goto_10

    .line 208
    :pswitch_8e  #0x900002c7
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "device"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto/16 :goto_10

    .line 205
    :pswitch_9b  #0x900002c6
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "brand"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto/16 :goto_10

    .line 250
    :sswitch_a8
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getLongInteger()J

    move-result-wide v2

    invoke-static {v2, v3}, Ljava/math/BigInteger;->valueOf(J)Ljava/math/BigInteger;

    move-result-object v2

    invoke-virtual {v2}, Ljava/math/BigInteger;->toByteArray()[B

    move-result-object v2

    const-string v3, "rsa_public_exponent"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto/16 :goto_10

    .line 247
    :sswitch_bd
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getInteger()I

    move-result v2

    const-string v3, "key_size"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V

    goto/16 :goto_10

    .line 244
    :sswitch_ca
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getDigest()I

    move-result v2

    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v2

    invoke-virtual {v1, v2}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    goto/16 :goto_10

    .line 241
    :sswitch_d9
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getKeyPurpose()I

    move-result v2

    invoke-static {v2}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v2

    invoke-virtual {v0, v2}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    goto/16 :goto_10

    .line 238
    :sswitch_e8
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getEcCurve()I

    move-result v2

    const-string v3, "ec_curve"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V

    goto/16 :goto_10

    .line 235
    :sswitch_f5
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getAlgorithm()I

    move-result v2

    const-string v3, "algorithm"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putInt(Ljava/lang/String;I)V

    goto/16 :goto_10

    .line 232
    :sswitch_102
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "certificate_subject_der"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto/16 :goto_10

    .line 229
    :sswitch_10f
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "second_imei"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto/16 :goto_10

    .line 202
    :sswitch_11c
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "attestation_challenge"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto/16 :goto_10

    .line 199
    :sswitch_129
    iget-object v2, v2, Landroid/hardware/security/keymint/KeyParameter;->value:Landroid/hardware/security/keymint/KeyParameterValue;

    invoke-virtual {v2}, Landroid/hardware/security/keymint/KeyParameterValue;->getBlob()[B

    move-result-object v2

    const-string v3, "certificate_serial"

    invoke-virtual {p0, v3, v2}, Landroid/os/Bundle;->putByteArray(Ljava/lang/String;[B)V

    goto/16 :goto_10

    .line 262
    :cond_136
    const-string p1, "purposes"

    invoke-static {v0}, Lcom/ur/manager/UrFrameworkBridge;->toIntArray(Ljava/util/ArrayList;)[I

    move-result-object v0

    invoke-virtual {p0, p1, v0}, Landroid/os/Bundle;->putIntArray(Ljava/lang/String;[I)V

    .line 263
    const-string p1, "digests"

    invoke-static {v1}, Lcom/ur/manager/UrFrameworkBridge;->toIntArray(Ljava/util/ArrayList;)[I

    move-result-object v0

    invoke-virtual {p0, p1, v0}, Landroid/os/Bundle;->putIntArray(Ljava/lang/String;[I)V

    return-void

    nop

    :sswitch_data_14a
    .sparse-switch
        -0x7ffffc12 -> :sswitch_129
        -0x6ffffd3c -> :sswitch_11c
        -0x6ffffd2d -> :sswitch_10f
        -0x6ffffc11 -> :sswitch_102
        0x10000002 -> :sswitch_f5
        0x1000000a -> :sswitch_e8
        0x20000001 -> :sswitch_d9
        0x20000005 -> :sswitch_ca
        0x30000003 -> :sswitch_bd
        0x500000c8 -> :sswitch_a8
    .end sparse-switch

    :pswitch_data_174
    .packed-switch -0x6ffffd3a
        :pswitch_9b  #900002c6
        :pswitch_8e  #900002c7
        :pswitch_82  #900002c8
        :pswitch_76  #900002c9
        :pswitch_6a  #900002ca
        :pswitch_5e  #900002cb
        :pswitch_52  #900002cc
        :pswitch_46  #900002cd
    .end packed-switch

    :pswitch_data_188
    .packed-switch 0x600003f0
        :pswitch_3a  #600003f0
        :pswitch_2e  #600003f1
    .end packed-switch
.end method

.method private static shouldBypass()Z
    .registers 2

    .line 425
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->currentPackageName()Ljava/lang/String;

    move-result-object v0

    if-eqz v0, :cond_11

    .line 426
    const-string v1, "com.ur.manager"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_f

    goto :goto_11

    :cond_f
    const/4 v0, 0x0

    return v0

    :cond_11
    :goto_11
    const/4 v0, 0x1

    return v0
.end method

.method private static shouldBypassGmsAlias(Ljava/lang/String;)Z
    .registers 2

    if-eqz p0, :cond_11

    .line 105
    invoke-static {}, Lcom/ur/manager/UrFrameworkBridge;->currentPackageName()Ljava/lang/String;

    move-result-object v0

    invoke-static {v0}, Lcom/ur/manager/UrFrameworkBridge;->isGooglePlayServicesPackage(Ljava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_11

    .line 106
    invoke-static {p0}, Lcom/ur/manager/UrFrameworkBridge;->isSensitiveGmsStorageAlias(Ljava/lang/String;)Z

    move-result p0

    return p0

    :cond_11
    const/4 p0, 0x0

    return p0
.end method

.method private static toIntArray(Ljava/util/ArrayList;)[I
    .registers 4
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Ljava/util/ArrayList<",
            "Ljava/lang/Integer;",
            ">;)[I"
        }
    .end annotation

    .line 484
    invoke-virtual {p0}, Ljava/util/ArrayList;->size()I

    move-result v0

    new-array v0, v0, [I

    const/4 v1, 0x0

    .line 485
    :goto_7
    invoke-virtual {p0}, Ljava/util/ArrayList;->size()I

    move-result v2

    if-ge v1, v2, :cond_1c

    .line 486
    invoke-virtual {p0, v1}, Ljava/util/ArrayList;->get(I)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/Integer;

    invoke-virtual {v2}, Ljava/lang/Integer;->intValue()I

    move-result v2

    aput v2, v0, v1

    add-int/lit8 v1, v1, 0x1

    goto :goto_7

    :cond_1c
    return-object v0
.end method
