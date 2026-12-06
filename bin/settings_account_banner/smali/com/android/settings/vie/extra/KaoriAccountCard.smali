.class public Lcom/android/settings/vie/extra/KaoriAccountCard;
.super Ljava/lang/Object;
.source "KaoriAccountCard.java"


# static fields
.field private static final FALLBACK_ID_ARROW_RIGHT:I = 0x7f0b014e

.field private static final FALLBACK_ID_TEXT_RIGHT:I = 0x7f0b0da0

.field private static final FALLBACK_RES_NEW_DEVICE_CARD_BG:I = 0x7f08133a


# direct methods
.method public constructor <init>()V
    .registers 1

    .line 23
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method public static createView(Landroid/view/ViewGroup;)Landroid/view/View;
    .registers 17

    .line 45
    invoke-virtual/range {p0 .. p0}, Landroid/view/ViewGroup;->getContext()Landroid/content/Context;

    move-result-object v1

    .line 47
    const-string v0, "drawable"

    const v2, 0x7f08133a

    const-string v3, "new_device_card_back_ground"

    invoke-static {v1, v3, v0, v2}, Lcom/android/settings/vie/extra/KaoriAccountCard;->resolveResId(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;I)I

    move-result v0

    .line 48
    const v2, 0x7f0b014e

    const-string v3, "arrow_right"

    const-string v4, "id"

    invoke-static {v1, v3, v4, v2}, Lcom/android/settings/vie/extra/KaoriAccountCard;->resolveResId(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;I)I

    move-result v2

    .line 49
    const-string v3, "text_right"

    const v5, 0x7f0b0da0

    invoke-static {v1, v3, v4, v5}, Lcom/android/settings/vie/extra/KaoriAccountCard;->resolveResId(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;I)I

    move-result v3

    .line 51
    new-instance v4, Landroid/widget/LinearLayout;

    invoke-direct {v4, v1}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 52
    const/4 v5, 0x0

    invoke-virtual {v4, v5}, Landroid/widget/LinearLayout;->setOrientation(I)V

    .line 53
    const/16 v6, 0x10

    invoke-virtual {v4, v6}, Landroid/widget/LinearLayout;->setGravity(I)V

    .line 54
    new-instance v7, Landroid/view/ViewGroup$MarginLayoutParams;

    const/4 v8, -0x1

    const/4 v9, -0x2

    invoke-direct {v7, v8, v9}, Landroid/view/ViewGroup$MarginLayoutParams;-><init>(II)V

    invoke-virtual {v4, v7}, Landroid/widget/LinearLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 57
    invoke-virtual {v4, v5}, Landroid/widget/LinearLayout;->setBackgroundColor(I)V

    .line 59
    new-instance v7, Landroid/widget/RelativeLayout;

    invoke-direct {v7, v1}, Landroid/widget/RelativeLayout;-><init>(Landroid/content/Context;)V

    .line 60
    invoke-virtual {v7, v6}, Landroid/widget/RelativeLayout;->setGravity(I)V

    .line 61
    new-instance v10, Landroid/widget/LinearLayout$LayoutParams;

    .line 63
    const/high16 v11, 0x42c80000    # 100.0f

    invoke-static {v1, v11}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v11

    invoke-direct {v10, v8, v11}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 61
    invoke-virtual {v7, v10}, Landroid/widget/RelativeLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 64
    nop

    .line 66
    const/4 v10, 0x0

    :try_start_56
    invoke-virtual {v1, v0}, Landroid/content/Context;->getDrawable(I)Landroid/graphics/drawable/Drawable;

    move-result-object v0
    :try_end_5a
    .catchall {:try_start_56 .. :try_end_5a} :catchall_5b

    .line 68
    goto :goto_5d

    .line 67
    :catchall_5b
    move-exception v0

    move-object v0, v10

    .line 69
    :goto_5d
    if-nez v0, :cond_75

    .line 70
    new-instance v0, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v0}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    .line 71
    const v11, -0xe1e1e2

    invoke-virtual {v0, v11}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    .line 72
    const/high16 v11, 0x41a00000    # 20.0f

    invoke-static {v1, v11}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v11

    int-to-float v11, v11

    invoke-virtual {v0, v11}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 73
    nop

    .line 75
    :cond_75
    invoke-virtual {v7, v0}, Landroid/widget/RelativeLayout;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 76
    sget-object v0, Landroid/view/ViewOutlineProvider;->BACKGROUND:Landroid/view/ViewOutlineProvider;

    invoke-virtual {v7, v0}, Landroid/widget/RelativeLayout;->setOutlineProvider(Landroid/view/ViewOutlineProvider;)V

    .line 77
    const/4 v11, 0x1

    invoke-virtual {v7, v11}, Landroid/widget/RelativeLayout;->setClipToOutline(Z)V

    .line 80
    new-instance v0, Lcom/android/settings/vie/extra/WallpaperBlur;

    invoke-direct {v0, v1}, Lcom/android/settings/vie/extra/WallpaperBlur;-><init>(Landroid/content/Context;)V

    .line 81
    new-instance v12, Landroid/widget/RelativeLayout$LayoutParams;

    invoke-direct {v12, v8, v8}, Landroid/widget/RelativeLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v0, v12}, Lcom/android/settings/vie/extra/WallpaperBlur;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 84
    sget-object v12, Landroid/widget/ImageView$ScaleType;->CENTER_CROP:Landroid/widget/ImageView$ScaleType;

    invoke-virtual {v0, v12}, Lcom/android/settings/vie/extra/WallpaperBlur;->setScaleType(Landroid/widget/ImageView$ScaleType;)V

    .line 85
    new-instance v12, Landroid/graphics/drawable/ColorDrawable;

    const/high16 v13, 0x30000000

    invoke-direct {v12, v13}, Landroid/graphics/drawable/ColorDrawable;-><init>(I)V

    invoke-virtual {v0, v12}, Lcom/android/settings/vie/extra/WallpaperBlur;->setForeground(Landroid/graphics/drawable/Drawable;)V

    .line 86
    invoke-virtual {v7, v0}, Landroid/widget/RelativeLayout;->addView(Landroid/view/View;)V

    .line 89
    new-instance v0, Landroid/widget/LinearLayout;

    invoke-direct {v0, v1}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 90
    invoke-virtual {v0, v11}, Landroid/widget/LinearLayout;->setOrientation(I)V

    .line 91
    invoke-virtual {v0, v6}, Landroid/widget/LinearLayout;->setGravity(I)V

    .line 92
    new-instance v6, Landroid/widget/RelativeLayout$LayoutParams;

    invoke-direct {v6, v9, v9}, Landroid/widget/RelativeLayout$LayoutParams;-><init>(II)V

    .line 95
    const/high16 v12, 0x42480000    # 50.0f

    invoke-static {v1, v12}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v13

    invoke-virtual {v6, v13}, Landroid/widget/RelativeLayout$LayoutParams;->setMarginStart(I)V

    .line 96
    invoke-virtual {v0, v6}, Landroid/widget/LinearLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 98
    new-instance v6, Landroid/widget/ImageView;

    invoke-direct {v6, v1}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;)V

    .line 99
    const v13, 0x1020006

    invoke-virtual {v6, v13}, Landroid/widget/ImageView;->setId(I)V

    .line 100
    new-instance v13, Landroid/widget/LinearLayout$LayoutParams;

    const/high16 v14, 0x42180000    # 38.0f

    invoke-static {v1, v14}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v15

    invoke-static {v1, v14}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v14

    invoke-direct {v13, v15, v14}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 101
    const/16 v14, 0x11

    iput v14, v13, Landroid/widget/LinearLayout$LayoutParams;->gravity:I

    .line 102
    const/high16 v15, 0x41200000    # 10.0f

    invoke-static {v1, v15}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v5

    iput v5, v13, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    .line 103
    const/high16 v5, 0x40c00000    # 6.0f

    invoke-static {v1, v5}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v5

    invoke-virtual {v13, v5}, Landroid/widget/LinearLayout$LayoutParams;->setMarginStart(I)V

    .line 104
    invoke-virtual {v6, v13}, Landroid/widget/ImageView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 105
    sget-object v5, Landroid/widget/ImageView$ScaleType;->FIT_CENTER:Landroid/widget/ImageView$ScaleType;

    invoke-virtual {v6, v5}, Landroid/widget/ImageView;->setScaleType(Landroid/widget/ImageView$ScaleType;)V

    .line 106
    invoke-virtual {v6, v11}, Landroid/widget/ImageView;->setAdjustViewBounds(Z)V

    .line 107
    invoke-virtual {v0, v6}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 108
    invoke-virtual {v7, v0}, Landroid/widget/RelativeLayout;->addView(Landroid/view/View;)V

    .line 111
    new-instance v0, Landroid/widget/LinearLayout;

    invoke-direct {v0, v1}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 112
    invoke-virtual {v0, v11}, Landroid/widget/LinearLayout;->setOrientation(I)V

    .line 113
    invoke-virtual {v0, v14}, Landroid/widget/LinearLayout;->setGravity(I)V

    .line 114
    new-instance v5, Landroid/widget/RelativeLayout$LayoutParams;

    invoke-direct {v5, v9, v9}, Landroid/widget/RelativeLayout$LayoutParams;-><init>(II)V

    .line 117
    const/high16 v6, 0x425c0000    # 55.0f

    invoke-static {v1, v6}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v6

    iput v6, v5, Landroid/widget/RelativeLayout$LayoutParams;->topMargin:I

    .line 118
    invoke-static {v1, v12}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v6

    invoke-virtual {v5, v6}, Landroid/widget/RelativeLayout$LayoutParams;->setMarginStart(I)V

    .line 119
    invoke-virtual {v0, v5}, Landroid/widget/LinearLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 121
    new-instance v5, Landroid/widget/TextView;

    invoke-direct {v5, v1}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 122
    const v6, 0x1020016

    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setId(I)V

    .line 123
    new-instance v6, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v6, v9, v9}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 126
    iput v14, v6, Landroid/widget/LinearLayout$LayoutParams;->gravity:I

    .line 127
    const/high16 v12, 0x40200000    # 2.5f

    invoke-static {v1, v12}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v13

    iput v13, v6, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    .line 128
    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 129
    const/high16 v6, 0x41400000    # 12.0f

    invoke-virtual {v5, v11, v6}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 130
    invoke-virtual {v5, v10, v11}, Landroid/widget/TextView;->setTypeface(Landroid/graphics/Typeface;I)V

    .line 131
    invoke-virtual {v5, v8}, Landroid/widget/TextView;->setTextColor(I)V

    .line 132
    invoke-virtual {v5, v11}, Landroid/widget/TextView;->setSingleLine(Z)V

    .line 134
    new-instance v13, Landroid/graphics/drawable/GradientDrawable;

    sget-object v10, Landroid/graphics/drawable/GradientDrawable$Orientation;->BL_TR:Landroid/graphics/drawable/GradientDrawable$Orientation;

    const v6, -0x62959901

    const/4 v8, 0x0

    filled-new-array {v6, v8}, [I

    move-result-object v6

    invoke-direct {v13, v10, v6}, Landroid/graphics/drawable/GradientDrawable;-><init>(Landroid/graphics/drawable/GradientDrawable$Orientation;[I)V

    .line 137
    const/high16 v6, 0x41700000    # 15.0f

    invoke-static {v1, v6}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v6

    int-to-float v6, v6

    invoke-virtual {v13, v6}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 138
    const/high16 v6, 0x3f800000    # 1.0f

    invoke-static {v1, v6}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v8

    const v10, 0x4dffffff    # 5.3687088E8f

    invoke-virtual {v13, v8, v10}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    .line 139
    invoke-virtual {v5, v13}, Landroid/widget/TextView;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 140
    invoke-static {v1, v15}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v8

    const/high16 v10, 0x40000000    # 2.0f

    invoke-static {v1, v10}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v13

    invoke-static {v1, v15}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v6

    invoke-static {v1, v10}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v10

    invoke-virtual {v5, v8, v13, v6, v10}, Landroid/widget/TextView;->setPadding(IIII)V

    .line 141
    invoke-virtual {v0, v5}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 143
    new-instance v5, Landroid/widget/TextView;

    invoke-direct {v5, v1}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 144
    const v6, 0x1020010

    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setId(I)V

    .line 145
    new-instance v6, Landroid/widget/LinearLayout$LayoutParams;

    const/4 v8, 0x0

    invoke-direct {v6, v8, v8}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 146
    invoke-virtual {v0, v5}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 148
    new-instance v5, Landroid/widget/TextView;

    invoke-direct {v5, v1}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 149
    new-instance v6, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v6, v9, v9}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 152
    iput v14, v6, Landroid/widget/LinearLayout$LayoutParams;->gravity:I

    .line 153
    invoke-static {v1, v12}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v8

    iput v8, v6, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    .line 154
    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 155
    const-string v6, "Mod by Usagi"

    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 156
    invoke-virtual {v5, v11, v15}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 157
    const/4 v6, -0x1

    invoke-virtual {v5, v6}, Landroid/widget/TextView;->setTextColor(I)V

    .line 158
    invoke-virtual {v0, v5}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 160
    invoke-virtual {v7, v0}, Landroid/widget/RelativeLayout;->addView(Landroid/view/View;)V

    .line 163
    new-instance v5, Landroid/widget/LinearLayout;

    invoke-direct {v5, v1}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 164
    invoke-virtual {v5, v11}, Landroid/widget/LinearLayout;->setOrientation(I)V

    .line 165
    new-instance v0, Landroid/widget/RelativeLayout$LayoutParams;

    .line 167
    const/high16 v6, 0x431b0000    # 155.0f

    invoke-static {v1, v6}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v6

    const/4 v8, -0x1

    invoke-direct {v0, v8, v6}, Landroid/widget/RelativeLayout$LayoutParams;-><init>(II)V

    .line 168
    const/high16 v6, 0x43340000    # 180.0f

    invoke-static {v1, v6}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v6

    invoke-virtual {v0, v6}, Landroid/widget/RelativeLayout$LayoutParams;->setMarginStart(I)V

    .line 169
    invoke-virtual {v5, v0}, Landroid/widget/LinearLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 171
    new-instance v6, Landroid/widget/TextView;

    invoke-direct {v6, v1}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 172
    new-instance v0, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v0, v9, v9}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 175
    iput v14, v0, Landroid/widget/LinearLayout$LayoutParams;->gravity:I

    .line 176
    invoke-static {v1, v12}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v8

    iput v8, v0, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    .line 177
    invoke-virtual {v6, v0}, Landroid/widget/TextView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 178
    const-string v0, "HyperUR"

    invoke-virtual {v6, v0}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 179
    const/high16 v0, 0x41400000    # 12.0f

    invoke-virtual {v6, v11, v0}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 180
    const/4 v8, -0x1

    invoke-virtual {v6, v8}, Landroid/widget/TextView;->setTextColor(I)V

    .line 182
    :try_start_20a
    invoke-virtual {v1}, Landroid/content/Context;->getAssets()Landroid/content/res/AssetManager;

    move-result-object v0

    const-string v8, "fonts/Evolve-Sans-Bold.otf"

    invoke-static {v0, v8}, Landroid/graphics/Typeface;->createFromAsset(Landroid/content/res/AssetManager;Ljava/lang/String;)Landroid/graphics/Typeface;

    move-result-object v0

    .line 183
    invoke-virtual {v6, v0}, Landroid/widget/TextView;->setTypeface(Landroid/graphics/Typeface;)V
    :try_end_217
    .catchall {:try_start_20a .. :try_end_217} :catchall_218

    .line 186
    goto :goto_21e

    .line 184
    :catchall_218
    move-exception v0

    .line 185
    sget-object v0, Landroid/graphics/Typeface;->DEFAULT_BOLD:Landroid/graphics/Typeface;

    invoke-virtual {v6, v0}, Landroid/widget/TextView;->setTypeface(Landroid/graphics/Typeface;)V

    .line 187
    :goto_21e
    invoke-virtual {v5, v6}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 189
    new-instance v0, Landroid/widget/FrameLayout;

    invoke-direct {v0, v1}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;)V

    .line 190
    new-instance v6, Landroid/widget/LinearLayout$LayoutParams;

    .line 191
    const/high16 v8, 0x42d50000    # 106.5f

    invoke-static {v1, v8}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v8

    .line 192
    const/high16 v10, 0x43220000    # 162.0f

    invoke-static {v1, v10}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v10

    invoke-direct {v6, v8, v10}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 193
    iput v14, v6, Landroid/widget/LinearLayout$LayoutParams;->gravity:I

    .line 194
    invoke-static {v1, v12}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v8

    iput v8, v6, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    .line 195
    invoke-virtual {v0, v6}, Landroid/widget/FrameLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 197
    new-instance v6, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v6}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    .line 198
    const/4 v8, 0x0

    invoke-virtual {v6, v8}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    .line 199
    const/high16 v8, 0x41500000    # 13.0f

    invoke-static {v1, v8}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v10

    int-to-float v10, v10

    invoke-virtual {v6, v10}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 200
    invoke-virtual {v0, v6}, Landroid/widget/FrameLayout;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 201
    sget-object v6, Landroid/view/ViewOutlineProvider;->BACKGROUND:Landroid/view/ViewOutlineProvider;

    invoke-virtual {v0, v6}, Landroid/widget/FrameLayout;->setOutlineProvider(Landroid/view/ViewOutlineProvider;)V

    .line 202
    invoke-virtual {v0, v11}, Landroid/widget/FrameLayout;->setClipToOutline(Z)V

    .line 204
    new-instance v6, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v6}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    .line 205
    const/4 v10, 0x0

    invoke-virtual {v6, v10}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    .line 206
    invoke-static {v1, v8}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v8

    int-to-float v8, v8

    invoke-virtual {v6, v8}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 207
    const/high16 v8, 0x40600000    # 3.5f

    invoke-static {v1, v8}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v8

    const/4 v10, -0x1

    invoke-virtual {v6, v8, v10}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    .line 208
    invoke-virtual {v0, v6}, Landroid/widget/FrameLayout;->setForeground(Landroid/graphics/drawable/Drawable;)V

    .line 210
    new-instance v6, Lcom/android/settings/vie/extra/WallpaperView;

    invoke-direct {v6, v1}, Lcom/android/settings/vie/extra/WallpaperView;-><init>(Landroid/content/Context;)V

    .line 211
    new-instance v8, Landroid/widget/FrameLayout$LayoutParams;

    invoke-direct {v8, v10, v10}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v6, v8}, Lcom/android/settings/vie/extra/WallpaperView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 214
    sget-object v8, Landroid/widget/ImageView$ScaleType;->CENTER_CROP:Landroid/widget/ImageView$ScaleType;

    invoke-virtual {v6, v8}, Lcom/android/settings/vie/extra/WallpaperView;->setScaleType(Landroid/widget/ImageView$ScaleType;)V

    .line 215
    invoke-virtual {v0, v6}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;)V

    .line 217
    new-instance v6, Landroid/widget/TextClock;

    invoke-direct {v6, v1}, Landroid/widget/TextClock;-><init>(Landroid/content/Context;)V

    .line 218
    new-instance v8, Landroid/widget/FrameLayout$LayoutParams;

    invoke-direct {v8, v9, v9}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    .line 221
    const/high16 v9, 0x40e00000    # 7.0f

    invoke-static {v1, v9}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v10

    iput v10, v8, Landroid/widget/FrameLayout$LayoutParams;->topMargin:I

    .line 222
    invoke-static {v1, v9}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v9

    invoke-virtual {v8, v9}, Landroid/widget/FrameLayout$LayoutParams;->setMarginStart(I)V

    .line 223
    invoke-virtual {v6, v8}, Landroid/widget/TextClock;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 224
    const-string v8, " hh:mm:ss "

    invoke-virtual {v6, v8}, Landroid/widget/TextClock;->setFormat12Hour(Ljava/lang/CharSequence;)V

    .line 225
    const-string v8, " HH:mm:ss "

    invoke-virtual {v6, v8}, Landroid/widget/TextClock;->setFormat24Hour(Ljava/lang/CharSequence;)V

    .line 226
    const/4 v8, 0x2

    invoke-virtual {v6, v8, v15}, Landroid/widget/TextClock;->setTextSize(IF)V

    .line 227
    const/4 v8, 0x0

    invoke-virtual {v6, v8, v11}, Landroid/widget/TextClock;->setTypeface(Landroid/graphics/Typeface;I)V

    .line 229
    invoke-virtual {v1}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v8

    invoke-virtual {v8}, Landroid/content/res/Resources;->getConfiguration()Landroid/content/res/Configuration;

    move-result-object v8

    iget v8, v8, Landroid/content/res/Configuration;->uiMode:I

    and-int/lit8 v8, v8, 0x30

    const/16 v9, 0x20

    if-ne v8, v9, :cond_2d2

    goto :goto_2d3

    :cond_2d2
    const/4 v11, 0x0

    .line 231
    :goto_2d3
    new-instance v8, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v8}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    .line 232
    const/high16 v9, 0x41e00000    # 28.0f

    invoke-static {v1, v9}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v9

    int-to-float v9, v9

    invoke-virtual {v8, v9}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 233
    const v9, -0xe6e6e7

    if-eqz v11, :cond_2ef

    .line 234
    invoke-virtual {v8, v9}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    .line 235
    const/4 v10, -0x1

    invoke-virtual {v6, v10}, Landroid/widget/TextClock;->setTextColor(I)V

    goto :goto_2f8

    .line 237
    :cond_2ef
    const v10, -0x80809

    invoke-virtual {v8, v10}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    .line 238
    invoke-virtual {v6, v9}, Landroid/widget/TextClock;->setTextColor(I)V

    .line 240
    :goto_2f8
    invoke-virtual {v6, v8}, Landroid/widget/TextClock;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 241
    const/high16 v8, 0x40800000    # 4.0f

    invoke-static {v1, v8}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v9

    const/high16 v10, 0x3f800000    # 1.0f

    invoke-static {v1, v10}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v11

    invoke-static {v1, v8}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v8

    invoke-static {v1, v10}, Lcom/android/settings/vie/extra/KaoriAccountCard;->dp(Landroid/content/Context;F)I

    move-result v10

    invoke-virtual {v6, v9, v11, v8, v10}, Landroid/widget/TextClock;->setPadding(IIII)V

    .line 242
    invoke-virtual {v0, v6}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;)V

    .line 244
    invoke-virtual {v5, v0}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 245
    invoke-virtual {v7, v5}, Landroid/widget/RelativeLayout;->addView(Landroid/view/View;)V

    .line 246
    invoke-virtual {v4, v7}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 249
    new-instance v0, Landroid/widget/LinearLayout;

    invoke-direct {v0, v1}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 250
    const v5, 0x1020018

    invoke-virtual {v0, v5}, Landroid/widget/LinearLayout;->setId(I)V

    .line 251
    new-instance v5, Landroid/widget/LinearLayout$LayoutParams;

    const/4 v8, 0x0

    invoke-direct {v5, v8, v8}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v0, v5}, Landroid/widget/LinearLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 253
    new-instance v5, Landroid/widget/TextView;

    invoke-direct {v5, v1}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 254
    invoke-virtual {v5, v3}, Landroid/widget/TextView;->setId(I)V

    .line 255
    new-instance v3, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v3, v8, v8}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v5, v3}, Landroid/widget/TextView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 256
    invoke-virtual {v0, v5}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 258
    new-instance v3, Landroid/widget/ImageView;

    invoke-direct {v3, v1}, Landroid/widget/ImageView;-><init>(Landroid/content/Context;)V

    .line 259
    invoke-virtual {v3, v2}, Landroid/widget/ImageView;->setId(I)V

    .line 260
    new-instance v1, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v1, v8, v8}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    invoke-virtual {v3, v1}, Landroid/widget/ImageView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 261
    invoke-virtual {v0, v3}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 263
    invoke-virtual {v4, v0}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 264
    return-object v4
.end method

.method private static dp(Landroid/content/Context;F)I
    .registers 3

    .line 40
    invoke-virtual {p0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object p0

    invoke-virtual {p0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object p0

    .line 41
    const/4 v0, 0x1

    invoke-static {v0, p1, p0}, Landroid/util/TypedValue;->applyDimension(IFLandroid/util/DisplayMetrics;)F

    move-result p0

    invoke-static {p0}, Ljava/lang/Math;->round(F)I

    move-result p0

    return p0
.end method

.method private static resolveResId(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;I)I
    .registers 5

    .line 30
    :try_start_0
    invoke-virtual {p0}, Landroid/content/Context;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {p0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;

    move-result-object p0

    invoke-virtual {v0, p1, p2, p0}, Landroid/content/res/Resources;->getIdentifier(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I

    move-result p0
    :try_end_c
    .catchall {:try_start_0 .. :try_end_c} :catchall_10

    .line 31
    if-eqz p0, :cond_f

    .line 32
    return p0

    .line 35
    :cond_f
    goto :goto_11

    .line 34
    :catchall_10
    move-exception p0

    .line 36
    :goto_11
    return p3
.end method
