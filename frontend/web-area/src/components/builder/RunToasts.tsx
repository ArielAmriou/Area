import { Toast, type ToastContentValue, type ToastQueue } from "@heroui/react";
import { useTranslation } from "react-i18next";

/** The failures of the runs, bottom left. They stay until the user closes them. */
function RunToasts({ queue }: { queue: ToastQueue }) {
  const { t } = useTranslation();
  return (
    // Expanded: each failure is readable without hovering the stack.
    <Toast.Provider isExpanded aria-label={t("runs.notifications")} placement="bottom start" queue={queue} width={400}>
      {({ toast }) => {
        const { title, description } = toast.content as ToastContentValue;
        return (
          <Toast className="border-2 border-danger" placement="bottom start" toast={toast} variant="danger">
            <Toast.Indicator variant="danger" />
            <Toast.Content className="min-w-0 pr-6">
              <Toast.Title>{title}</Toast.Title>
              {description && <Toast.Description className="line-clamp-4 break-words">{description}</Toast.Description>}
            </Toast.Content>
            {/* Always shown, not only on hover: a touch screen has none. */}
            <Toast.CloseButton aria-label={t("runs.dismiss")} className="pointer-events-auto! opacity-100!" />
          </Toast>
        );
      }}
    </Toast.Provider>
  );
}

export default RunToasts;
