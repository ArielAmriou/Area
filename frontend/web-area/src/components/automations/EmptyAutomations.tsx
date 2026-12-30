import { useTranslation } from "react-i18next";
import { Link as RouterLink } from "react-router";
import type { Idea } from "../../api/automations";
import Icon from "../ui/Icon";
import ServiceFlow from "./ServiceFlow";
import { primaryButton, surface } from "../ui/styles";

function DashedTile() {
  return (
    <>
      <span className="w-10 border-t-2 border-dashed border-stroke" />
      <span className="grid size-12 place-items-center rounded-[10px] border-[1.5px] border-dashed border-stroke text-[17px] font-bold text-muted">
        ?
      </span>
    </>
  );
}

/** Home page of an account with no automation yet: an invitation to create one, and ideas. */
function EmptyAutomations({ ideas }: { ideas: Idea[] }) {
  const { t } = useTranslation();
  return (
    <>
      <section
        aria-labelledby="empty-title"
        className={`${surface} flex flex-wrap items-center justify-between gap-x-8 gap-y-6 p-8 max-sm:p-4`}
      >
        <div aria-hidden="true" className="flex items-center">
          <span className="grid size-12 place-items-center rounded-[10px] bg-brand text-brand-foreground">
            <Icon name="bolt" />
          </span>
          <DashedTile />
          <DashedTile />
        </div>
        <div className="flex grow basis-90 flex-col gap-1">
          <h2 className="text-xl font-bold tracking-tight" id="empty-title">
            {t("empty.title")}
          </h2>
          <p className="text-muted">{t("empty.text")}</p>
        </div>
        <RouterLink className={primaryButton} to="/automations/new">
          <Icon small name="plus" />
          {t("home.newAutomation")}
        </RouterLink>
      </section>

      <section aria-labelledby="ideas-title" className="flex flex-col gap-4">
        <h2 className="text-sm font-semibold text-muted" id="ideas-title">
          {t("empty.ideasTitle")}
        </h2>
        <ul className="grid grid-cols-[repeat(auto-fit,minmax(240px,1fr))] gap-4">
          {ideas.map((idea) => (
            <li key={idea.id} className={`${surface} flex flex-col gap-4 p-6`}>
              <ServiceFlow steps={idea.steps} />
              <div className="flex items-end justify-between gap-4">
                <h3 className="font-semibold">{idea.title}</h3>
                <RouterLink
                  aria-label={t("empty.useIdea", { title: idea.title })}
                  className="tip-end grid size-12 shrink-0 place-items-center rounded-[10px] border-2 border-edge bg-surface text-foreground hover:bg-sunken"
                  data-tip={t("empty.useIdeaTip")}
                  to="/automations/new"
                >
                  <Icon name="arrowRight" />
                </RouterLink>
              </div>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

export default EmptyAutomations;
