import { useState, type SyntheticEvent } from "react";
import { Button, Description, FieldError, Form, Input, Label, TextField } from "@heroui/react";
import { useTranslation } from "react-i18next";
import { Link as RouterLink, useNavigate } from "react-router";
import AppLayout from "../../components/layout/AppLayout";
import FormAlert from "../../components/form/FormAlert";
import { pageTitle, primaryButton, secondaryButton, surface } from "../../components/ui/styles";
import { createWorkflow } from "../../api/automations";
import { useCurrentUser } from "../../hooks/useCurrentUser";

/**
 * First step of a new automation: its name. The server creates it empty, then the editor opens
 * to add its steps.
 */
function NewAutomation() {
  const { t } = useTranslation();
  const user = useCurrentUser();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [isPending, setPending] = useState(false);

  const onSubmit = async (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    const name = String(new FormData(e.currentTarget).get("name")).trim();
    setError(null);
    setPending(true);
    try {
      const { status, workflow } = await createWorkflow(name);
      if (workflow) {
        navigate(`/automations/${workflow.id}/edit`);
        return;
      }
      setError(status === 422 ? t("newAutomation.nameRefused") : t("common.somethingWrong"));
    } catch {
      setError(t("common.cantReach"));
    } finally {
      setPending(false);
    }
  };

  return (
    <AppLayout narrow user={user}>
      <h1 className={pageTitle}>{t("newAutomation.title")}</h1>

      <Form className={`${surface} flex flex-col gap-6 p-8 max-sm:p-4`} onSubmit={onSubmit}>
        {error && <FormAlert message={error} />}

        <TextField
          isRequired
          fullWidth
          className="gap-2"
          maxLength={50}
          name="name"
          validate={(value) => (value.trim() === "" ? t("newAutomation.enterName") : null)}
        >
          <Label className="text-sm font-semibold">{t("newAutomation.name")}</Label>
          <Description className="text-sm text-muted">{t("newAutomation.nameHint")}</Description>
          <Input autoFocus className="h-12 text-base" />
          <FieldError className="text-sm font-semibold" />
        </TextField>

        <div className="flex flex-wrap justify-end gap-3">
          <RouterLink
            className={`${secondaryButton} inline-flex items-center bg-surface px-6 text-foreground no-underline hover:bg-sunken`}
            to="/"
          >
            {t("common.cancel")}
          </RouterLink>
          <Button className={primaryButton} isPending={isPending} type="submit">
            {t("newAutomation.create")}
          </Button>
        </div>
      </Form>
    </AppLayout>
  );
}

export default NewAutomation;
