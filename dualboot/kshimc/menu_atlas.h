/* Minimalist Golden Erdtree dual-boot UI for Xiaomi Pad 6S Pro (sheng).
 *
 * Included by lvgl_port.c after the shared event/confirm helpers.
 * Exposes ONLY 4 actions on the main screen:
 *   - macOS (UniXNU v20)
 *   - Android (HyperOS 4)
 *   - Restart (重启)
 *   - Power Off (关机)
 * Designed to let the full-screen golden tree wallpaper shine unobstructed in
 * the upper and center canvas, with floating obsidian-gold glass cards below.
 */
#if defined(CONFIG_KSHIM_UI_ATLAS) && CONFIG_KSHIM_UI_ATLAS

#define ATLAS_BG          0x0c0805
#define ATLAS_GLASS       0x140e08
#define ATLAS_GLASS_DEEP  0x1c1208
#define ATLAS_GOLD_BORDER 0xd4a24c
#define ATLAS_GOLD_GLOW   0xffe49e
#define ATLAS_GOLD_HI     0xb87314
#define ATLAS_GOLD_LO     0x593105
#define ATLAS_GOLD_ACCENT 0xffd269
#define ATLAS_TEXT        0xfff9eb
#define ATLAS_MUTED       0xe6d3a7
#define ATLAS_ANDROID     0x6ee7a8
#define ATLAS_MAC         0xfff4d6
#define ATLAS_POWER_RED   0xff8a7a

#include "atlas_icons.h"

static lv_obj_t *mAtlasRoot;
static lv_obj_t *mAtlasLayer;
static lv_obj_t *mAtlasStatus;
static lv_obj_t *mAtlasAutoValue;
static const lv_font_t *mAtlasTitleFont;
static const lv_font_t *mAtlasNavFont;
static const lv_font_t *mAtlasBodyFont;
static uint8_t mAtlasBuilt;
static int mAtlasIdxMac = -1;
static int mAtlasIdxAndroid = -1;

static int32_t AtlasW(void) { return (int32_t)mContext->LogicalWidth; }
static int32_t AtlasH(void) { return (int32_t)mContext->LogicalHeight; }

static lv_obj_t *AtlasBox(lv_obj_t *Parent, int32_t X, int32_t Y, int32_t W, int32_t H,
                          uint32_t Bg, lv_opa_t Opa, int32_t Radius, uint32_t Border,
                          int32_t BorderW)
{
  lv_obj_t *Box = lv_obj_create(Parent);
  if (Box == NULL) return NULL;
  lv_obj_set_pos(Box, X, Y);
  lv_obj_set_size(Box, W, H);
  lv_obj_set_style_bg_color(Box, lv_color_hex(Bg), 0);
  lv_obj_set_style_bg_opa(Box, Opa, 0);
  lv_obj_set_style_radius(Box, Radius, 0);
  lv_obj_set_style_border_width(Box, BorderW, 0);
  lv_obj_set_style_border_color(Box, lv_color_hex(Border), 0);
  lv_obj_set_style_pad_all(Box, 0, 0);
  lv_obj_set_style_outline_width(Box, 0, 0);
  lv_obj_set_style_shadow_width(Box, 0, 0);
  lv_obj_remove_flag(Box, LV_OBJ_FLAG_SCROLLABLE);
  return Box;
}

static lv_obj_t *AtlasText(lv_obj_t *Parent, const char *Text, const lv_font_t *Font,
                           uint32_t Color, int32_t X, int32_t Y, int32_t W, int32_t H)
{
  lv_obj_t *Label = lv_label_create(Parent);
  if (Label == NULL) return NULL;
  lv_label_set_text(Label, Text != NULL ? Text : "");
  lv_obj_set_pos(Label, X, Y);
  if (W > 0) lv_obj_set_width(Label, W);
  if (H > 0) lv_obj_set_height(Label, H);
  lv_obj_set_style_text_font(Label, Font, 0);
  lv_obj_set_style_text_color(Label, lv_color_hex(Color), 0);
  lv_obj_set_style_bg_opa(Label, LV_OPA_TRANSP, 0);
  lv_obj_set_style_border_width(Label, 0, 0);
  lv_obj_set_style_pad_all(Label, 0, 0);
  lv_label_set_long_mode(Label, LV_LABEL_LONG_CLIP);
  lv_obj_remove_flag(Label, LV_OBJ_FLAG_CLICKABLE);
  return Label;
}

static void AtlasIcon(lv_obj_t *Parent, kshim_menu_role_t Role, int32_t X, int32_t Y,
                      uint32_t Color)
{
  const lv_image_dsc_t *Asset = AtlasIconAsset(Role);
  if (Asset == NULL) return;
  lv_obj_t *Icon = lv_image_create(Parent);
  if (Icon == NULL) return;
  lv_image_set_src(Icon, Asset);
  lv_obj_set_pos(Icon, X, Y);
  lv_obj_set_style_img_recolor(Icon, lv_color_hex(Color), 0);
  lv_obj_set_style_img_recolor_opa(Icon, LV_OPA_COVER, 0);
  lv_obj_remove_flag(Icon, LV_OBJ_FLAG_CLICKABLE);
}

static void AtlasRowFocused(lv_event_t *Event)
{
  lv_obj_t *Row = lv_event_get_target_obj(Event);
  lv_event_code_t Code = lv_event_get_code(Event);
  if (Row == NULL) return;
  if (Code == LV_EVENT_FOCUSED) lv_obj_add_state(Row, LV_STATE_CHECKED);
  else if (Code == LV_EVENT_DEFOCUSED) lv_obj_remove_state(Row, LV_STATE_CHECKED);
}

static void AtlasRowClicked(lv_event_t *Event)
{
  if (Event == NULL || mContext == NULL || lv_event_get_code(Event) != LV_EVENT_CLICKED)
    return;
  lv_indev_t *Input = lv_event_get_indev(Event);
  if (Input != NULL && lv_indev_get_type(Input) == LV_INDEV_TYPE_POINTER) return;
  int Index = (int)(intptr_t)lv_event_get_user_data(Event);
  if (Index >= 0 && (size_t)Index < mContext->EntryCount)
    KshimConfirmIndex((size_t)Index);
}

static void AtlasApplyGoldStyle(lv_obj_t *Obj, int32_t FocusBorderW, int32_t GlowW)
{
  lv_obj_set_style_border_opa(Obj, LV_OPA_40, 0);
  lv_obj_set_style_shadow_width(Obj, 24, 0);
  lv_obj_set_style_shadow_color(Obj, lv_color_hex(0x000000), 0);
  lv_obj_set_style_shadow_opa(Obj, LV_OPA_40, 0);

  lv_state_t States[2] = {LV_STATE_FOCUS_KEY, LV_STATE_CHECKED};
  for (int s = 0; s < 2; ++s) {
    lv_state_t St = States[s];
    lv_obj_set_style_bg_color(Obj, lv_color_hex(ATLAS_GOLD_HI), St);
    lv_obj_set_style_bg_grad_color(Obj, lv_color_hex(ATLAS_GOLD_LO), St);
    lv_obj_set_style_bg_grad_dir(Obj, LV_GRAD_DIR_VER, St);
    lv_obj_set_style_bg_opa(Obj, LV_OPA_80, St);
    lv_obj_set_style_border_color(Obj, lv_color_hex(ATLAS_GOLD_GLOW), St);
    lv_obj_set_style_border_opa(Obj, LV_OPA_COVER, St);
    lv_obj_set_style_border_width(Obj, FocusBorderW, St);
    lv_obj_set_style_shadow_width(Obj, GlowW, St);
    lv_obj_set_style_shadow_color(Obj, lv_color_hex(0xffbe42), St);
    lv_obj_set_style_shadow_opa(Obj, LV_OPA_50, St);
  }
}

static lv_obj_t *AtlasBuildOsCard(lv_obj_t *Parent, int32_t X, int32_t Y, int32_t W, int32_t H,
                                  int Index, kshim_menu_role_t IconRole, uint32_t IconColor,
                                  const char *Title, const char *Subtitle)
{
  lv_obj_t *Card = AtlasBox(Parent, X, Y, W, H, ATLAS_GLASS, LV_OPA_60, 30,
                            ATLAS_GOLD_BORDER, 2);
  if (Card == NULL) return NULL;
  AtlasApplyGoldStyle(Card, 4, 44);

  /* Circular obsidian-gold icon emblem */
  lv_obj_t *Emblem = AtlasBox(Card, 48, (H - 124) / 2, 124, 124,
                              ATLAS_GLASS_DEEP, LV_OPA_70, LV_RADIUS_CIRCLE,
                              ATLAS_GOLD_BORDER, 2);
  if (Emblem != NULL) {
    lv_obj_set_style_border_opa(Emblem, LV_OPA_60, 0);
    lv_obj_remove_flag(Emblem, LV_OBJ_FLAG_CLICKABLE);
    AtlasIcon(Emblem, IconRole, (124 - 56) / 2, (124 - 56) / 2, IconColor);
  }

  AtlasText(Card, Title, mAtlasTitleFont, ATLAS_TEXT, 212, 82, W - 248, 76);
  AtlasText(Card, Subtitle, mAtlasBodyFont, ATLAS_MUTED, 212, 174, W - 248, 42);

  /* Subtle warm golden underline accent */
  lv_obj_t *Bar = AtlasBox(Card, 212, 236, 128, 4, ATLAS_GOLD_ACCENT, LV_OPA_70,
                           2, ATLAS_GOLD_ACCENT, 0);
  if (Bar != NULL) lv_obj_remove_flag(Bar, LV_OBJ_FLAG_CLICKABLE);

  if (Index >= 0) {
    lv_obj_add_flag(Card, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_add_event_cb(Card, AtlasRowFocused, LV_EVENT_ALL, NULL);
    lv_obj_add_event_cb(Card, AtlasRowClicked, LV_EVENT_CLICKED, (void *)(intptr_t)Index);
    lv_group_add_obj((lv_group_t *)mContext->Group, Card);
  }
  return Card;
}

static lv_obj_t *AtlasBuildActionPill(lv_obj_t *Parent, int32_t X, int32_t Y, int32_t W, int32_t H,
                                      int Index, kshim_menu_role_t IconRole, uint32_t IconColor,
                                      const char *Label)
{
  lv_obj_t *Pill = AtlasBox(Parent, X, Y, W, H, ATLAS_GLASS, LV_OPA_60, H / 2,
                            ATLAS_GOLD_BORDER, 2);
  if (Pill == NULL) return NULL;
  AtlasApplyGoldStyle(Pill, 3, 30);

  AtlasIcon(Pill, IconRole, 58, (H - 56) / 2, IconColor);
  lv_obj_t *Txt = AtlasText(Pill, Label, mAtlasNavFont, ATLAS_TEXT, 138, (H - 52) / 2, W - 168, 56);
  if (Txt != NULL) lv_obj_align(Txt, LV_ALIGN_LEFT_MID, 140, 0);

  if (Index >= 0) {
    lv_obj_add_flag(Pill, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_add_event_cb(Pill, AtlasRowFocused, LV_EVENT_ALL, NULL);
    lv_obj_add_event_cb(Pill, AtlasRowClicked, LV_EVENT_CLICKED, (void *)(intptr_t)Index);
    lv_group_add_obj((lv_group_t *)mContext->Group, Pill);
  }
  return Pill;
}

static void AtlasRefreshStatus(void)
{
  if (mContext == NULL || mAtlasStatus == NULL) return;
  char Text[192];
  if (mContext->CountdownMs == 0U) {
    snprintf(Text, sizeof(Text), "%s", kshim_menu_text(
        mContext->CountdownCancelled != 0U ? KSHIM_TEXT_ENV_CANCELLED : KSHIM_TEXT_ENV_OFF));
  } else {
    const char *Name = "";
    if ((int)mContext->InitialIndex == mAtlasIdxMac)
      Name = "macOS";
    else if ((int)mContext->InitialIndex == mAtlasIdxAndroid)
      Name = "Android";
    else if (mContext->InitialIndex < mContext->EntryCount &&
             mContext->Entries[mContext->InitialIndex] != NULL)
      Name = mContext->Entries[mContext->InitialIndex];
    snprintf(Text, sizeof(Text), "%u 秒后自动启动 %s",
             (unsigned)(mContext->CountdownMs / 1000U), Name);
  }
  lv_label_set_text(mAtlasStatus, Text);
}

static void AtlasRebuild(size_t Initial)
{
  if (!mAtlasBuilt || mAtlasLayer == NULL || mContext == NULL) return;
  lv_group_t *Group = (lv_group_t *)mContext->Group;
  mAtlasAutoValue = NULL;
  if (Group != NULL) lv_group_remove_all_objs(Group);
  lv_obj_clean(mAtlasLayer);

  /* Resolve the exact 4 entry indices: macOS, Android, Restart, Power Off */
  int IdxMac = -1, IdxAndroid = -1, IdxRestart = -1, IdxOff = -1;
  for (size_t i = 0; i < mContext->EntryCount; ++i) {
    kshim_menu_role_t R = mContext->Roles[i];
    if (IdxAndroid < 0 && (R == KSHIM_MENU_ROLE_ANDROID || R == KSHIM_MENU_ROLE_BASE)) {
      IdxAndroid = (int)i;
    } else if (IdxMac < 0 && (R == KSHIM_MENU_ROLE_INTERNAL || R == KSHIM_MENU_ROLE_UNKNOWN)) {
      IdxMac = (int)i;
    } else if (IdxRestart < 0 && R == KSHIM_MENU_ROLE_RESTART) {
      IdxRestart = (int)i;
    } else if (IdxOff < 0 && R == KSHIM_MENU_ROLE_OFF) {
      IdxOff = (int)i;
    }
  }
  mAtlasIdxMac = IdxMac;
  mAtlasIdxAndroid = IdxAndroid;

  const int32_t W = AtlasW();
  const int32_t H = AtlasH();

  /* Two hero OS cards in the lower-middle zone so the golden tree shines above */
  const int32_t CardW = 860;
  const int32_t CardH = 312;
  const int32_t CardGap = 96;
  const int32_t CardsX = (W - (CardW * 2 + CardGap)) / 2;
  const int32_t CardsY = H * 57 / 100; /* ~1158 on 2032px canvas */

  lv_obj_t *FocusObj = NULL;
  lv_obj_t *FirstObj = NULL;

  if (IdxMac >= 0) {
    lv_obj_t *MacCard = AtlasBuildOsCard(
        mAtlasLayer, CardsX, CardsY, CardW, CardH,
        IdxMac, KSHIM_MENU_ROLE_INTERNAL, ATLAS_MAC,
        "macOS", "macOS 27.3 \u00b7 Answers v20");
    if (FirstObj == NULL) FirstObj = MacCard;
    if ((int)Initial == IdxMac) FocusObj = MacCard;
  }

  if (IdxAndroid >= 0) {
    int32_t AndroidX = (IdxMac >= 0) ? (CardsX + CardW + CardGap) : ((W - CardW) / 2);
    lv_obj_t *AndCard = AtlasBuildOsCard(
        mAtlasLayer, AndroidX, CardsY, CardW, CardH,
        IdxAndroid, KSHIM_MENU_ROLE_ANDROID, ATLAS_ANDROID,
        "Android", "HyperOS 4 \u00b7 OS4.0.4.0");
    if (FirstObj == NULL) FirstObj = AndCard;
    if ((int)Initial == IdxAndroid) FocusObj = AndCard;
  }

  /* Two sleek floating power-action pills centered below the OS cards */
  const int32_t PillW = 360;
  const int32_t PillH = 104;
  const int32_t PillGap = 64;
  const int32_t PillsX = (W - (PillW * 2 + PillGap)) / 2;
  const int32_t PillsY = CardsY + CardH + 84; /* ~1554 on 2032px canvas */

  if (IdxRestart >= 0) {
    lv_obj_t *RstPill = AtlasBuildActionPill(
        mAtlasLayer, PillsX, PillsY, PillW, PillH,
        IdxRestart, KSHIM_MENU_ROLE_RESTART, ATLAS_GOLD_ACCENT,
        KSHIM_MENU_LABEL_RESTART);
    if (FirstObj == NULL) FirstObj = RstPill;
    if ((int)Initial == IdxRestart) FocusObj = RstPill;
  }

  if (IdxOff >= 0) {
    int32_t OffX = (IdxRestart >= 0) ? (PillsX + PillW + PillGap) : ((W - PillW) / 2);
    lv_obj_t *OffPill = AtlasBuildActionPill(
        mAtlasLayer, OffX, PillsY, PillW, PillH,
        IdxOff, KSHIM_MENU_ROLE_OFF, ATLAS_POWER_RED,
        KSHIM_MENU_LABEL_OFF);
    if (FirstObj == NULL) FirstObj = OffPill;
    if ((int)Initial == IdxOff) FocusObj = OffPill;
  }

  if (Group != NULL) {
    lv_obj_t *Target = FocusObj != NULL ? FocusObj : FirstObj;
    if (Target != NULL) {
      lv_group_focus_obj(Target);
      lv_obj_add_state(Target, LV_STATE_CHECKED);
    }
  }

  AtlasRefreshStatus();
  lv_obj_invalidate(lv_screen_active());
}

static int KshimAtlasInit(void)
{
  if (mAtlasBuilt) return 0;
  if (mContext == NULL) return -1;
  mAtlasTitleFont = mTitleFont != NULL ? mTitleFont : &lv_font_montserrat_20;
  mAtlasNavFont   = mRowFont   != NULL ? mRowFont   : &lv_font_montserrat_20;
  mAtlasBodyFont  = mStatusFont != NULL ? mStatusFont : &lv_font_montserrat_20;

  lv_obj_t *Screen = lv_screen_active();
  const int32_t W = AtlasW();
  const int32_t H = AtlasH();
  const int32_t Margin = 96;
  const int32_t FooterY = H - 120;

  mAtlasRoot = AtlasBox(Screen, 0, 0, W, H, ATLAS_BG, LV_OPA_COVER, 0, ATLAS_BG, 0);
  if (mAtlasRoot == NULL) return -1;

  if (mAtlasWallpaperReady != 0U) {
    lv_obj_t *BgImg = lv_image_create(mAtlasRoot);
    if (BgImg != NULL) {
      lv_obj_set_pos(BgImg, 0, 0);
      lv_obj_set_size(BgImg, W, H);
      lv_image_set_src(BgImg, &mAtlasWallpaperImage);
      lv_image_set_inner_align(BgImg, LV_IMAGE_ALIGN_STRETCH);
      lv_image_set_antialias(BgImg, true);
      lv_obj_remove_flag(BgImg, LV_OBJ_FLAG_CLICKABLE);
    }
  } else {
    lv_obj_set_style_bg_grad_color(mAtlasRoot, lv_color_hex(0x211408), 0);
    lv_obj_set_style_bg_grad_dir(mAtlasRoot, LV_GRAD_DIR_VER, 0);
  }

  /* Minimalist top-left title with golden accent bar */
  lv_obj_t *Accent = AtlasBox(mAtlasRoot, Margin, 58, 7, 108, ATLAS_GOLD_ACCENT,
                              LV_OPA_COVER, 4, ATLAS_GOLD_ACCENT, 0);
  if (Accent != NULL) {
    lv_obj_set_style_bg_grad_color(Accent, lv_color_hex(0x9a6214), 0);
    lv_obj_set_style_bg_grad_dir(Accent, LV_GRAD_DIR_VER, 0);
    lv_obj_remove_flag(Accent, LV_OBJ_FLAG_CLICKABLE);
  }
  AtlasText(mAtlasRoot, "Xiaomi Pad 6S Pro", mAtlasTitleFont, ATLAS_TEXT,
            Margin + 28, 50, W * 50 / 100, 74);
  AtlasText(mAtlasRoot, "macOS 27.3 \u00b7 HyperOS 4 \u00b7 SM8550", mAtlasBodyFont, ATLAS_MUTED,
            Margin + 30, 130, W * 55 / 100, 40);

  /* Minimalist top-right device badge */
  lv_obj_t *Badge = AtlasBox(mAtlasRoot, W - Margin - 360, 72, 360, 62,
                             ATLAS_GLASS, LV_OPA_60, 31, ATLAS_GOLD_BORDER, 2);
  if (Badge != NULL) {
    lv_obj_set_style_border_opa(Badge, LV_OPA_40, 0);
    lv_obj_remove_flag(Badge, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_t *BadgeTxt = AtlasText(Badge, "16GB \u00b7 Answers v20", mAtlasBodyFont,
                                   ATLAS_GOLD_GLOW, 0, 0, 360, 38);
    if (BadgeTxt != NULL) {
      lv_obj_set_style_text_align(BadgeTxt, LV_TEXT_ALIGN_CENTER, 0);
      lv_obj_align(BadgeTxt, LV_ALIGN_CENTER, 0, 0);
    }
  }

  /* Transparent overlay container for the 4 interactive items */
  mAtlasLayer = AtlasBox(mAtlasRoot, 0, 0, W, H, ATLAS_BG, LV_OPA_TRANSP, 0, ATLAS_BG, 0);
  if (mAtlasLayer == NULL) return -1;
  lv_obj_remove_flag(mAtlasLayer, LV_OBJ_FLAG_CLICKABLE);

  /* Subtle golden footer hairline + status row */
  lv_obj_t *Div = AtlasBox(mAtlasRoot, Margin, FooterY - 18, W - 2 * Margin, 2,
                           ATLAS_GOLD_BORDER, LV_OPA_30, 0, ATLAS_GOLD_BORDER, 0);
  if (Div != NULL) lv_obj_remove_flag(Div, LV_OBJ_FLAG_CLICKABLE);

  AtlasText(mAtlasRoot, KSHIM_MENU_TEXT_HELP, mAtlasBodyFont, ATLAS_MUTED,
            Margin, FooterY + 12, W * 36 / 100, 44);
  mAtlasStatus = AtlasText(mAtlasRoot, "", mAtlasBodyFont, ATLAS_GOLD_GLOW,
                           W * 34 / 100, FooterY + 12, W * 32 / 100, 44);
  if (mAtlasStatus != NULL)
    lv_obj_set_style_text_align(mAtlasStatus, LV_TEXT_ALIGN_CENTER, 0);
  lv_obj_t *RightNote = AtlasText(mAtlasRoot, "Answers \u00b7 DualBoot", mAtlasBodyFont,
                                  ATLAS_MUTED, W - Margin - 360, FooterY + 12, 360, 44);
  if (RightNote != NULL)
    lv_obj_set_style_text_align(RightNote, LV_TEXT_ALIGN_RIGHT, 0);

  mAtlasBuilt = 1U;
  AtlasRebuild(0U);
  return 0;
}

static void KshimAtlasRefresh(void)
{
  if (!mAtlasBuilt || mContext == NULL) return;
  AtlasRebuild(mContext->InitialIndex);
}

#endif /* CONFIG_KSHIM_UI_ATLAS */
