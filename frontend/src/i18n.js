import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

i18n
    .use(initReactI18next)
    .init({
        resources: {
            en: {
                translation: {
                    "widgetCustomization": "Widget Customization",
                    "customizeWidget": "Customize the appearance and content of your chat widget.",
                    "applyChanges": "Apply Changes",
                    "newPage": "View Demo Store",
                    "livePreview": "Live Preview",
                    "desktop": "Desktop",
                    "tablet": "Tablet",
                    "mobile": "Mobile",
                    "ai.assistant_title": "AI Shopping Assistant",
                    "ai.assistant_description": "Your personal stylist and shopping expert.",
                    "ai.input_placeholder": "Try asking: Summer wedding guest or Minimalist home office",
                    "ai.try_asking": "Try asking:"
                }
            }
        },
        lng: "en",
        fallbackLng: "en",
        interpolation: {
            escapeValue: false
        }
    });

export default i18n;
