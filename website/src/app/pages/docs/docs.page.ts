import { ChangeDetectionStrategy, Component, computed, effect, inject, input, resource } from '@angular/core';
import { Title } from '@angular/platform-browser';
import { RouterLink } from '@angular/router';
import { ContentService } from '../../core/content.service';
import { DocContentComponent } from '../../content/doc-content.component';
import { DocLayoutComponent, NavGroup } from '../../content/doc-layout.component';
import { BLOB } from '../../core/links';

// A page of the language docs (the wiki's docs/Language pages, MYLA-631) or,
// with the route's `section`, a lesson of the tutorial (docs/Tutorial, MYLA-1778).
@Component({
  selector: 'app-docs-page',
  imports: [DocLayoutComponent, DocContentComponent, RouterLink],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <app-doc-layout [nav]="nav()" [toc]="page.value()?.toc ?? []" [ready]="!!page.value()">
      @if (page.value(); as p) {
        <div class="crumbs"><a [routerLink]="'/' + section()">{{ tutorial() ? 'Tutorial' : 'Docs' }}</a>@if (p.slug) {<span>/</span><span>{{ p.title }}</span>}</div>
        <h1 class="title">{{ p.slug || tutorial() ? p.title : 'The Myla language' }}</h1>
        <app-doc-content [html]="p.html" [examples]="p.examples" />
        <div class="pager">
          @if (p.prev; as prev) {
            <a class="card interactive prev" [routerLink]="prev.route"><span>← Previous</span><b>{{ prev.title }}</b></a>
          } @else {
            <span></span>
          }
          @if (p.next; as next) {
            <a class="card interactive next" [routerLink]="next.route"><span>Next →</span><b>{{ next.title }}</b></a>
          }
        </div>
        <p class="edit"><a [href]="blob + '/' + p.source" target="_blank" rel="noopener">Edit this page on GitHub</a> · the site's docs are the repository's wiki.</p>
      } @else if (page.value() === null) {
        <h1>Lost in hyperspace</h1>
        <p>This page couldn't be loaded. <a [routerLink]="'/' + section()">Back to the overview</a>.</p>
      } @else {
        <div class="skeleton"><i></i><i></i><i></i><i></i></div>
      }
    </app-doc-layout>
  `,
  styleUrl: '../page.scss',
})
export class DocsPage {
  readonly slug = input<string>('');
  readonly section = input('docs', { transform: (s: string | undefined) => s ?? 'docs' });
  readonly tutorial = computed(() => this.section() === 'tutorial');
  private readonly content = inject(ContentService);
  readonly blob = BLOB;
  readonly site = resource({ loader: () => this.content.site().catch(() => null) });
  readonly page = resource({
    params: () => ({ slug: this.slug() ?? '', tutorial: this.tutorial() }),
    loader: ({ params }) => (params.tutorial ? this.content.lesson(params.slug) : this.content.doc(params.slug)).catch(() => null),
  });
  readonly nav = computed<NavGroup[]>(() => {
    const s = this.site.value();
    if (!s) return [];
    if (this.tutorial()) {
      return [
        { title: 'Tutorial', links: s.tutorial.map((d, i) => ({ label: d.slug ? `${i}. ${d.title}` : 'Overview', route: d.route })) },
        { title: 'More', links: [{ label: 'The course', route: '/learn' }, { label: 'The language', route: '/docs' }, { label: 'Glossary', route: '/docs/glossary' }] },
      ];
    }
    return [
      { title: 'The language', links: s.docs.map((d) => ({ label: d.slug ? d.title : 'Overview', route: d.route })) },
      { title: 'More', links: [{ label: 'Tutorial', route: '/tutorial' }, { label: 'Standard library', route: '/reference' }, { label: 'Builtins', route: '/reference/builtins' }, { label: 'Quickstart', route: '/quickstart' }] },
    ];
  });

  constructor() {
    const title = inject(Title);
    effect(() => {
      const p = this.page.value();
      if (p) title.setTitle(`${p.slug || this.tutorial() ? p.title : 'Docs'} · Myla`);
    });
  }
}
