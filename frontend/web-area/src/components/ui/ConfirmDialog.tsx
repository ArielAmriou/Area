import type { ReactNode } from "react";
import { AlertDialog, Button } from "@heroui/react";
import { useTranslation } from "react-i18next";

type ConfirmDialogProps = {
  isOpen: boolean;
  onOpenChange: (isOpen: boolean) => void;
  title: string;
  /** What will happen, shown under the title. */
  children: ReactNode;
  /** Label of the button that confirms, such as "Delete". */
  confirmLabel: string;
  isPending?: boolean;
  onConfirm: () => void;
};

/** Asks before an action that can't be undone, such as a deletion. */
function ConfirmDialog({ isOpen, onOpenChange, title, children, confirmLabel, isPending, onConfirm }: ConfirmDialogProps) {
  const { t } = useTranslation();
  return (
    <AlertDialog.Backdrop isOpen={isOpen} onOpenChange={onOpenChange}>
      <AlertDialog.Container>
        <AlertDialog.Dialog className="sm:max-w-100">
          <AlertDialog.Header>
            <AlertDialog.Icon status="danger" />
            <AlertDialog.Heading>{title}</AlertDialog.Heading>
          </AlertDialog.Header>
          <AlertDialog.Body>{children}</AlertDialog.Body>
          <AlertDialog.Footer>
            <Button slot="close" variant="tertiary">
              {t("common.cancel")}
            </Button>
            <Button isPending={isPending} variant="danger" onPress={onConfirm}>
              {confirmLabel}
            </Button>
          </AlertDialog.Footer>
        </AlertDialog.Dialog>
      </AlertDialog.Container>
    </AlertDialog.Backdrop>
  );
}

export default ConfirmDialog;
