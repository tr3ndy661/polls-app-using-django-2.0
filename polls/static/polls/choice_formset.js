document.querySelectorAll("[data-choice-formset]").forEach((formset) => {
    const prefix = formset.dataset.formsetPrefix;
    const maxForms = Number(formset.dataset.maxForms);
    const totalForms = document.getElementById(`id_${prefix}-TOTAL_FORMS`);
    const formsContainer = formset.querySelector("[data-choice-forms]");
    const emptyFormTemplate = formset.querySelector("[data-empty-form]");
    const addButton = formset.querySelector("[data-add-choice]");

    const updateAddButton = () => {
        addButton.hidden = Number(totalForms.value) >= maxForms;
    };

    addButton.addEventListener("click", () => {
        const index = Number(totalForms.value);
        if (index >= maxForms) {
            updateAddButton();
            return;
        }

        const row = emptyFormTemplate.innerHTML.replace(/__prefix__/g, index);
        formsContainer.insertAdjacentHTML("beforeend", row);
        totalForms.value = String(index + 1);
        updateAddButton();
    });

    updateAddButton();
});
