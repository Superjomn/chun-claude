import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

export default defineConfig({
  integrations: [
    starlight({
      title: {{SITE_TITLE_JSON}},
      customCss: ['./src/styles/explainer.css'],
      sidebar: [
        { label: 'Start', items: [{ label: 'Overview', slug: 'index' }] },
      ],
    }),
  ],
});
