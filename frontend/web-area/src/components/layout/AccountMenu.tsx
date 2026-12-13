import { Dropdown, Label } from "@heroui/react";
import { useNavigate } from "react-router";
import { logout } from "../../api/auth";
import { initialsOf, type CurrentUser } from "../../hooks/useCurrentUser";
import Icon from "../ui/Icon";

/** The avatar of the top bar: a menu with the profile and the logout. */
function AccountMenu({ user }: { user: CurrentUser | null }) {
  const navigate = useNavigate();

  const onAction = async (key: string | number) => {
    if (key === "profile") {
      navigate("/profile");
      return;
    }
    try {
      await logout();
    } catch {
      // Server unreachable: the cookie stays, but the login page is still the right place.
    }
    navigate("/login", { replace: true });
  };

  return (
    <Dropdown>
      <Dropdown.Trigger
        aria-label="Account"
        className="tip-end grid size-12 shrink-0 cursor-pointer place-items-center rounded-full border border-bar-line bg-bar-hover text-sm font-bold text-bar-ink"
        data-tip="Account"
      >
        {user ? initialsOf(user.email) : "…"}
      </Dropdown.Trigger>
      <Dropdown.Popover className="min-w-60" placement="bottom end">
        {user && (
          <div className="flex flex-col px-4 pt-3 pb-1">
            <span className="text-xs text-muted">Signed in as</span>
            <span className="truncate text-sm font-semibold">{user.email}</span>
          </div>
        )}
        <Dropdown.Menu aria-label="Account" onAction={(key) => void onAction(key)}>
          <Dropdown.Item id="profile" textValue="Profile">
            <Label>Profile</Label>
          </Dropdown.Item>
          <Dropdown.Item id="logout" textValue="Log out" variant="danger">
            <div className="flex w-full items-center justify-between gap-2">
              <Label>Log out</Label>
              <Icon small name="logout" />
            </div>
          </Dropdown.Item>
        </Dropdown.Menu>
      </Dropdown.Popover>
    </Dropdown>
  );
}

export default AccountMenu;
