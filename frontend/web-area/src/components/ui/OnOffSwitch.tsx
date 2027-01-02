import { Switch } from "@heroui/react";
import { useTranslation } from "react-i18next";

type OnOffSwitchProps = {
  /** Accessible name: what the switch turns on and off. */
  label: string;
  isOn: boolean;
  /** Absent: the switch shows the state but can't be changed. */
  onChange?: (isOn: boolean) => void;
};

/** HeroUI Switch drawn as the design's: gray outline when off, ink track and yellow thumb when on. */
function OnOffSwitch({ label, isOn, onChange }: OnOffSwitchProps) {
  const { t } = useTranslation();
  const control = (
    <Switch
      aria-label={label}
      className="group inline-flex min-h-12 justify-center px-1.5"
      data-tip={onChange ? (isOn ? t("switch.turnOff") : t("switch.turnOn")) : undefined}
      isDisabled={!onChange}
      isSelected={isOn}
      onChange={onChange}
    >
      <Switch.Content>
        <Switch.Control className="h-8 w-13 rounded-full border-2 border-stroke [--switch-control-bg-checked-hover:var(--foreground)] [--switch-control-bg-checked:var(--foreground)] [--switch-control-bg-hover:var(--sunken)] [--switch-control-bg:var(--sunken)] group-data-[selected=true]:border-foreground">
          <Switch.Thumb className="ms-1 size-5 rounded-full bg-stroke shadow-none [--switch-thumb-offset:calc(100%-1.75rem)] group-data-[selected=true]:bg-brand group-data-[selected=true]:shadow-none" />
        </Switch.Control>
      </Switch.Content>
    </Switch>
  );

  // A disabled switch gets no hover, so its hint goes on a wrapper.
  return onChange ? control : <span data-tip={t("switch.locked")}>{control}</span>;
}

export default OnOffSwitch;
