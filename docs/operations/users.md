---
sources: [runewright_app/bootstrap_admin.py, runewright_app/roles.py, runewright_app/migrate.py, components/runewright-projects/src/runewright_projects/backend, components/runewright-documents/src/runewright_documents/backend/services.py]
---

# Users and roles

The pages for users come from the library `appkit-user`. Their texts are in German.

## Create the first administrator

The app has no default account. Set the [secrets](configuration.md#secrets) `run-admin-email` and `run-admin-password`, and run:

```bash
task admin:bootstrap
```

For each value, the command first checks the configured secret provider. If the
secret is missing there, it uses the corresponding environment variable or `.env`
entry, `RUN_ADMIN_EMAIL` or `RUN_ADMIN_PASSWORD`. Connection and authentication
errors in the secret provider are still reported.

The password needs at least 12 characters with an upper case letter, a lower case letter, a digit and a special character. The administrator must change it when they sign in for the first time. After that, remove `run-admin-password` from the environment.

You can run the command again at any time. It does nothing if there is an active administrator.

## Add a user

1. Sign in as an administrator and open `/admin/users`.
2. Click "Benutzer hinzufügen".
3. Enter the name, the email address and a first password.
4. Turn on "Superuser" only if the person should be an administrator.
5. Click "Benutzer speichern".

The user must choose a new password when they sign in for the first time.

## Let in a user who is waiting

A person who signs in with GitHub or Azure for the first time has no access yet. They see a page that says so. An administrator opens `/admin/users`, looks for the label "Ausstehend" and clicks the button "Benutzer freigeben".

This only happens if you have set up `oauth_providers` in the [configuration](configuration.md#settings-that-you-may-want-to-change), or if you turned off "Verifiziert" when you added the user.

## Passkeys

A passkey lets a person sign in without a password, with a fingerprint, face or security key.

1. Sign in and open `/profile`.
2. Under "Passkeys", enter a name and click "Passkey hinzufügen".
3. On the sign-in page, click "Passkey", or choose the passkey that the email field suggests.

The profile page also renames and deletes passkeys, and it can turn off the password of an account. Turning off the password needs a tested passkey and a second one as a reserve, or a synchronized passkey. A person who loses all passkeys then needs an administrator.

After a password sign-in, the app suggests setting up a passkey.

Passkeys need HTTPS, or HTTP on `localhost`. With another address, the app starts without them and writes a warning to the log. See [passkey settings](configuration.md#passkeys).

## Roles in a project

Each person sees only the projects of which they are a member. An administrator has no
special rights in a project.

| Role | May do |
|---|---|
| Reader | Open the project, see its members, and look at its documents |
| Editor | Also upload documents, correct what they are about, and delete them. Later, an editor also changes the ontology. |
| Owner | Also invite and remove people, change their roles, and delete the project |

The person who creates a project is its owner. To invite someone, open `/projects`,
click "Invite people" in the header, choose the project, and enter the email address of
their account. The app sends no email, and the person needs an [account](#add-a-user) first.

A project always keeps at least one owner. Before you delete the account of a person,
make somebody else the owner of their projects. Otherwise nobody can manage them.

## Roles of an account

`runewright_app/roles.py` contains the roles that an administrator can give to a user. There are two:

- "Runewright" (`runewright_user`) opens the app to a person in [appkit-host](../operations/deployment.md#in-appkit-host). If Runewright runs alone, it has no effect.
- "Projektmanager" (`runewright_project_manager`) has no effect yet, because no page checks it. Before Runewright was a plugin, its name was `project_manager`. `task db:upgrade` renames it.

The [UI spec](https://github.com/jenreh/runewright/blob/main/spec/ui-spec.md#2-people-and-rights) describes the planned rights.
