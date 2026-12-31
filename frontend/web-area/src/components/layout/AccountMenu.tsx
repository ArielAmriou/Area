import { Dropdown, Label } from "@heroui/react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router";
import { logout } from "../../api/auth";
import { initialsOf, type CurrentUser } from "../../hooks/useCurrentUser";
import Icon from "../ui/Icon";

/** The avatar of the top bar: a menu with the profile and the logout. */
function AccountMenu({ user }: { user: CurrentUser | null }) {
  const { t } = useTranslation();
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
        aria-label={t("layout.account")}
        className="tip-end grid size-12 shrink-0 cursor-pointer place-items-center rounded-full border border-bar-line bg-bar-hover text-sm font-bold text-bar-ink"
        data-tip={t("layout.account")}
      >
        {user ? initialsOf(user.email) : "…"}
      </Dropdown.Trigger>
      <Dropdown.Popover className="min-w-60" placement="bottom end">
        {user && (
          <div className="flex flex-col px-4 pt-3 pb-1">
            <span className="text-xs text-muted">{t("layout.signedInAs")}</span>
            <span className="truncate text-sm font-semibold">{user.email}</span>
          </div>
        )}
        <Dropdown.Menu aria-label={t("layout.account")} onAction={(key) => void onAction(key)}>
          <Dropdown.Item id="profile" textValue={t("layout.profile")}>
            <Label>{t("layout.profile")}</Label>
          </Dropdown.Item>
          <Dropdown.Item id="logout" textValue={t("layout.logOut")} variant="danger">
            <div className="flex w-full items-center justify-between gap-2">
              <Label>{t("layout.logOut")}</Label>
              <Icon small name="logout" />
            </div>
          </Dropdown.Item>
        </Dropdown.Menu>
      </Dropdown.Popover>
    </Dropdown>
  );
}

export default AccountMenu;
