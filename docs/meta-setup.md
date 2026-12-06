# Meta setup

What the plugin needs from Meta, and how to get it. You do these steps yourself; the agent never creates accounts,
accepts terms or handles passwords. Meta renames menus often: if a label differs, look for the closest one.

## 1. Business portfolio and assets
In [Meta Business Suite settings](https://business.facebook.com/settings) (Business portfolio):
- **Ad account** with a payment method. Note its ID (numbers after `act_`) -> `config.json` -> `meta.ad_account_id`.
- **Facebook Page** of the brand -> `meta.page_id` (Page -> About -> Page transparency, or Settings -> Pages).
- **Instagram account** (professional) connected to the portfolio -> `meta.instagram_user_id`. `meta.py check`
  lists what the token can see if you are not sure which ID to use.
- **Pixel / dataset** (Events Manager) installed on your site, with your lead events (sign-up, demo request)
  -> `meta.pixel_id` and `goals.events`. Without lead events Meta cannot optimize for leads and the reports can only
  show clicks.

## 2. App for the Marketing API
1. Go to [developers.facebook.com/apps](https://developers.facebook.com/apps) and create an app. Pick the use case
   for creating and managing ads with the Marketing API, and connect it to your business portfolio.
2. The app can stay in development mode: it only manages your own ad account. Standard access has lower rate
   limits, which is enough for a few dozen ads.

## 3. System user and token
In Business settings -> Users -> **System users**:
1. Add a system user (role *Admin* or *Employee*).
2. **Assign assets**: the ad account (manage campaigns), the Page, the Instagram account and the pixel.
3. **Generate token**: choose the app from step 2 and the permissions `ads_management`, `ads_read`,
   `business_management`, `pages_show_list`, `pages_read_engagement`, `instagram_basic`. Pick "never expires" if offered.
4. Put the token in your project's `.env` as `META_ACCESS_TOKEN=`. Don't paste it in the chat.

Check: `python <plugin>/tools/meta.py check` prints OK/NO for the token, permissions, ad account, pixel, Page and
Instagram.

## 4. Ad Library API (competitors' ads, optional)
1. Confirm your identity for ads about social issues at [facebook.com/ID](https://www.facebook.com/ID) (needs an ID
   document; Meta's own flow).
2. Accept the Ad Library API terms at [facebook.com/ads/library/api](https://www.facebook.com/ads/library/api).
3. Get a user access token for your app (Graph API Explorer -> your app -> Generate Access Token) and put it in
   `.env` as `META_AD_LIBRARY_TOKEN=`. These tokens expire after about an hour, or about 60 days if you
   exchange them for a long-lived one.

Check: `python <plugin>/tools/adlibrary.py --probe`. Through the API, Meta returns commercial ads only for ads shown
in the EU and the UK; elsewhere use the [Ad Library website](https://www.facebook.com/ads/library/) and paste what you
find into `incoming/`.

## 5. Spending limits
Set `limits.currency`, `limits.max_daily_budget` and `limits.max_total_spend` in `config.json`. With 0 the plugin
cannot switch anything on. You can also set an account spending limit in Ads Manager -> Billing as a second safety net.

## 6. Launch settings (`config.json -> meta`)
- `objective`: `OUTCOME_LEADS` (default), `OUTCOME_SALES` or `OUTCOME_TRAFFIC`.
- `optimization_event`: the standard pixel event Meta optimizes for (`LEAD`, `COMPLETE_REGISTRATION`, `CONTACT`,
  `SCHEDULE`, `START_TRIAL`, `PURCHASE`…). Your site must send it. For a custom event (e.g. `demo_booked`) create a
  **custom conversion** from it in Events Manager and put its ID in `custom_conversion_id`.
- `countries`, `age_min`, `advantage_audience` (1 = Meta may widen the audience): or a full Meta targeting object in
  `targeting`. Broad targeting is the usual choice for creative tests.
- `special_ad_categories`: `[]`, or the category when the offer is about credit or financial products, employment,
  housing or social issues and politics. Getting this wrong gets ads rejected or the account restricted.
- **EU targeting** (Digital Services Act): `dsa_beneficiary` (who the ad promotes, usually your brand or company) and
  `dsa_payor` (who pays). Launch refuses to start without them when any EU country is targeted.
- `ad_copy` (text around the video, the same in every ad of a round) and each CTA's `button`.
- `launch.adset_by`: `persona` (default; one ad set per persona when every hook has one) or `level` (one per
  awareness level).
- `launch.max_ads_per_adset`: a persona (or level) with more ads is split into even ad sets sharing its budget.

Advantage+ creative enhancements (automatic music, text, cropping) may be switched on by Meta by default. They change
your video, which muddies a creative test: check the ads in Ads Manager after `create` (they are paused) and switch off
what you don't want before you approve the launch.
