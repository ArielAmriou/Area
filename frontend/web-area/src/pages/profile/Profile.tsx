import { useState, type ReactNode } from "react";
import { AlertDialog, Button } from "@heroui/react";
import { useNavigate } from "react-router";
import { deleteAccount } from "../../api/auth";
import FormAlert from "../../components/form/FormAlert";
import AppLayout from "../../components/layout/AppLayout";
import Icon from "../../components/ui/Icon";
import { pageTitle, secondaryButton, surface } from "../../components/ui/styles";
import { initialsOf, useCurrentUser } from "../../hooks/useCurrentUser";

const dateFormat = new Intl.DateTimeFormat("en", { dateStyle: "long" });

const sectionTitle = "text-[17px] leading-6 font-semibold tracking-tight";

/** One line of the account details: a label, then its value. */
function Detail({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 border-t border-separator py-3 first:border-t-0">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="text-sm font-semibold break-all">{children}</dd>
    </div>
  );
}

/** Profile page: the details of the signed-in account, and a way to delete it. */
function Profile() {
  const user = useCurrentUser();
  const navigate = useNavigate();
  const [isConfirming, setConfirming] = useState(false);
  const [isPending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onDelete = async () => {
    setError(null);
    setPending(true);
    try {
      const status = await deleteAccount();
      if (status === 204) {
        navigate("/register", { replace: true });
        return;
      }
      setError("Your account couldn't be deleted. Try again.");
    } catch {
      setError("Can't reach the server. Try again.");
    } finally {
      setPending(false);
      setConfirming(false);
    }
  };

  return (
    <AppLayout narrow user={user}>
      <h1 className={pageTitle}>Profile</h1>

      <section aria-labelledby="details-title" className={`${surface} flex flex-col gap-4 p-6 max-sm:p-4`}>
        <div className="flex items-center gap-4">
          <span className="grid size-16 shrink-0 place-items-center rounded-full border-2 border-edge bg-brand text-xl font-bold text-brand-foreground">
            {user ? initialsOf(user.email) : "…"}
          </span>
          <div className="flex min-w-0 flex-col">
            <h2 className={sectionTitle} id="details-title">
              Your account
            </h2>
            <span className="truncate text-sm text-muted">{user?.email ?? "Loading…"}</span>
          </div>
        </div>
        {user && (
          <dl className="flex flex-col">
            <Detail label="Email">{user.email}</Detail>
            <Detail label="Member since">{dateFormat.format(new Date(user.created_at))}</Detail>
            <Detail label="Role">{user.is_superuser ? "Admin" : "Member"}</Detail>
          </dl>
        )}
        <p className="flex items-start gap-2 rounded-[10px] bg-sunken p-3 text-sm text-muted">
          <Icon small name="info" />
          Changing your email or password isn't available yet.
        </p>
      </section>

      <section aria-labelledby="delete-title" className={`${surface} flex flex-col gap-4 p-6 max-sm:p-4`}>
        <div className="flex flex-col gap-1">
          <h2 className={sectionTitle} id="delete-title">
            Delete your account
          </h2>
          <p className="text-sm text-muted">Your automations are deleted with it. This can't be undone.</p>
        </div>
        {error && <FormAlert message={error} />}
        <Button
          className={`${secondaryButton} w-fit border-danger bg-surface px-6 text-danger`}
          isDisabled={!user}
          variant="outline"
          onPress={() => setConfirming(true)}
        >
          <Icon small name="trash" />
          Delete my account
        </Button>
      </section>

      <AlertDialog.Backdrop isOpen={isConfirming} onOpenChange={setConfirming}>
        <AlertDialog.Container>
          <AlertDialog.Dialog className="sm:max-w-100">
            <AlertDialog.Header>
              <AlertDialog.Icon status="danger" />
              <AlertDialog.Heading>Delete your account?</AlertDialog.Heading>
            </AlertDialog.Header>
            <AlertDialog.Body>
              <p>
                <strong>{user?.email}</strong> and all its automations will be deleted. This can't be undone.
              </p>
            </AlertDialog.Body>
            <AlertDialog.Footer>
              <Button slot="close" variant="tertiary">
                Cancel
              </Button>
              <Button isPending={isPending} variant="danger" onPress={() => void onDelete()}>
                Delete my account
              </Button>
            </AlertDialog.Footer>
          </AlertDialog.Dialog>
        </AlertDialog.Container>
      </AlertDialog.Backdrop>
    </AppLayout>
  );
}

export default Profile;
