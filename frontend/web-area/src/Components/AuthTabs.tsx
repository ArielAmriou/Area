import { Tabs } from "@heroui/react";
import { useNavigate } from "react-router";

const paths = { signup: "/register", login: "/login" } as const;

type AuthTab = keyof typeof paths;

function AuthTabs({ selected }: { selected: AuthTab }) {
  const navigate = useNavigate();

  return (
    <Tabs
      className="w-full"
      selectedKey={selected}
      onSelectionChange={(key) => {
        if (key !== selected) navigate(paths[key as AuthTab]);
      }}
    >
      <Tabs.ListContainer>
        <Tabs.List aria-label="Authentication">
          <Tabs.Tab id="signup">
            Sign up
            <Tabs.Indicator />
          </Tabs.Tab>
          <Tabs.Tab id="login">
            Log in
            <Tabs.Indicator />
          </Tabs.Tab>
        </Tabs.List>
      </Tabs.ListContainer>
    </Tabs>
  );
}

export default AuthTabs;
