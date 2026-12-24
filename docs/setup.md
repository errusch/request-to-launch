# Connect your own Jira and Salesforce

The example opens without any of this. You need it when you want a plan of your own in Jira and on the deal in Salesforce. Both work with free accounts: a Jira site on the Free plan and a Salesforce Developer Edition org. Allow about 20 minutes. Salesforce can take another 30 minutes to accept a new app.

## Jira

1. Create an API token at [id.atlassian.com](https://id.atlassian.com/manage-profile/security/api-tokens). Choose **Create API token with scopes**, pick an end date, choose **Jira**, and select these three scopes: `read:jira-user`, `read:jira-work` and `write:jira-work`.
2. In Jira, choose **Spaces**, **Create space**, **Kanban**, **Team-managed**. Name it `Launch plans` and give it the key `LAUNCH`.
3. Run this and answer the three questions. The token stays hidden while you paste it.

   ```bash
   uv run launch connect jira
   ```

The command prints your site's name and tells you whether the space has every field the plan needs. If a work type has no due date field, it tells you where to add one.

## Salesforce

### The app that signs in

1. In Setup, open **External Client App Manager** and choose **New External Client App**. Name it `Request to Launch`, enter your email address, and leave the distribution state on **Local**.
2. Under **API (Enable OAuth Settings)**, turn on **Enable OAuth**. Enter `https://localhost/callback` as the callback URL. The form asks for one, but this sign-in never opens it. Add one scope: **Manage user data via APIs (api)**.
3. Under **Flow Enablement**, turn on **Enable Client Credentials Flow**. Choose **Create**.
4. Open the app's **Policies** tab and choose **Edit**. Turn on **Enable Client Credentials Flow** and enter the user the tool will run as. Your own user is fine in a test org.
5. On the **Settings** tab, under **OAuth Settings**, open **Consumer Key and Secret**. Salesforce sends a code to your email first.

### Five fields on the deal

In Setup, open **Object Manager**, **Opportunity**, **Fields & Relationships**, and choose **New** once for each field.

| Field | Type | Details |
| --- | --- | --- |
| Launch plan | URL | |
| Launch status | Picklist | Plan sent, At risk, Launched |
| Items to settle | Number | 18 digits, 0 decimal places |
| Next date at risk | Date | |
| Who has to act | Text | 255 characters |

### Sign in

```bash
uv run launch connect salesforce
```

It asks for the address under **Setup**, **My Domain** (it looks like `name.my.salesforce.com`), then for the key and the secret. After that it lists any field that is missing or locked.

## Send the plan

The example comes with every decision and date of its dry run. To plan it with dates of your own, open it with nothing decided, enter them under **Plan dates** and approve the list:

```bash
uv run launch review deals/cooper-city --from-start
```

Then run this command to put everything you approved into Jira and link it to the deal in Salesforce:

```bash
uv run launch send deals/cooper-city --make-deal
```

If the deal isn't in Salesforce yet, `--make-deal` creates it as won, along with its customer. Leave it out if your deal is already there. The tool finds it by its name and its customer.

Two more commands read the plan as it stands in Jira. Both write a note on it, and the first one also updates the deal:

```bash
uv run launch morning deals/cooper-city
uv run launch record deals/cooper-city
```

`launch morning` says which date is at risk and who has to act. `launch record` lists the tests that were marked as passed, and by whom.

## In a company's own Salesforce

Give the tool its own user, so it can only touch what it needs.

1. In Setup, open **Users**, **New User**. Choose the license **Salesforce Integration** and the profile **Minimum Access - API Only Integrations**.
2. On that user's page, assign the permission set license **Salesforce API Integration**.
3. Make a permission set called `Request to Launch` with that same license. Allow it to read and edit deals and to read accounts. Give it edit access to the five fields and read access to Amount and Account Name. If you want to use `--make-deal`, it also needs to create deals and accounts.
4. Assign the permission set to the user, and name this user under **Run As** in the app's policies.
5. If other people own the deals, share them with this user. Open **Sharing Settings**, **Opportunity Sharing Rules**, **New**. Base the rule on **Won equals True** and give read and write access.

## Where your credentials are kept

On a Mac they go into Keychain, under the name `request-to-launch`, and are never written to the project folder. On another system, set them as environment variables: `JIRA_SITE`, `JIRA_EMAIL`, `JIRA_TOKEN`, `SF_DOMAIN`, `SF_CLIENT_ID` and `SF_CLIENT_SECRET`.

To replace one later, add `--again` and press Enter for every value you want to keep.

```bash
uv run launch connect jira --again
```
