'use strict';
const $ = s => document.querySelector(s);
const app = $('#app'), modal = $('#overlay');
let lang = localStorage.getItem('ao-lang') === 'en' ? 'en' : 'ru';
let state, page = 'check', current = null, timer;
let setup = new URLSearchParams(location.hash.slice(1)).get('setup');
history.replaceState(null, '', '/');
let authMode = setup ? 'setup' : 'login';
const t = (ru, en) => lang === 'ru' ? ru : en;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const icons = {
 talk:'M4 3h16a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H9l-6 4v-4a2 2 0 0 1-1-2V5a2 2 0 0 1 2-2z M7 9h10 M7 13h6',
 check:'M20 6L9 17l-5-5', blocked:'M5 5l14 14M5 19L19 5',
 verify:'M12 2l9 4v6c0 5-6 9-9 10-3-1-9-5-9-10V6z M8 12l3 3 5-6',
 history:'M3 12a9 9 0 1 0 3-7L3 8 M3 3v5h5 M12 7v5l3 2',
 people:'M15 20v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M12 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M17 4a4 4 0 0 1 0 7 M18 14q4 1 4 6',
 plug:'M6 8h12v3a6 6 0 0 1-12 0z M9 3v5m6-5v5m-3 9v5',
 logout:'M10 4H4v16h6 M9 12h12m-4-4 4 4-4 4',
 download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
 arrow:'M4 12h16m-6-6 6 6-6 6', copy:'M8 8h12v13H8z M4 16V3h12',
 file:'M5 2h9l5 5v15H5z M14 2v6h5M8 13h8m-8 4h5',
 plus:'M12 4v16M4 12h16', code:'M7 8l-4 4 4 4m10-8 4 4-4 4M14 4l-4 16'
};
const icon = k => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[k]}"/></svg>`;
const brand = '<div class="brand"><span class="mark"><i></i><i></i><i></i><i></i></span>AI Orchestra</div>';
const role = key => ({
 owner:t('Владелец','Owner'), admin:t('Администратор','Administrator'), lead:t('Руководитель','Lead'),
 employee:t('Сотрудник','Employee'), reviewer:t('Ревьюер','Reviewer')
})[key];
const stage = key => ({architect:t('Архитектор','Architect'), qa:'QA', reviewer:t('Ревьюер','Reviewer')})[key];
const route = k => k==='api' ? 'OpenAI API' : t('Подписка ChatGPT','ChatGPT subscription');
const languages = () => `<div class="lang">${['ru','en'].map(k=>`<button type="button" data-lang="${k}" class="${lang===k?'active':''}">${k.toUpperCase()}</button>`).join('')}</div>`;
const opt = (key, text, value) => `<option value="${esc(key)}" ${key===value?'selected':''}>${esc(text)}</option>`;
const select = (name, caption, options) => `<label>${caption}<select name="${name}">${options}</select></label>`;
const input = (name, caption, value='', attrs='') => `<label>${caption}<input name="${name}" value="${esc(value)}" required ${attrs}></label>`;
const btn = (caption, extra='') => `<button class="primary" type="submit" ${extra}>${caption}</button>`;
const checked = (name, caption, value) => `<label class="row"><input name="${name}" type="checkbox" ${value?'checked':''}>${caption}</label>`;
const tag = (text, type='') => `<span class="tag ${type}">${text}</span>`;
const code = text => `<div class="codebox"><code>${esc(text)}</code></div>`;
function notify(msg) {
 clearTimeout(timer);
 const el=$('#notice'); el.textContent=msg; el.hidden=false;
 timer=setTimeout(()=>{el.hidden=true},5000);
}
function errorText(key) {
 return ({
  telegram:t('Не удалось подключиться. Проверьте токен и доступ к Telegram.','Connection failed. Check the token and Telegram access.'),
  webhook:t('У бота уже есть webhook. Создайте отдельного бота.','A webhook is already active. Use a separate bot.'),
  bot_busy:t('Бот уже подключён. Сначала отключите его.','Bot already connected. Disconnect it first.'),
  brief:t('Проверьте текст. Допускается до 1200 знаков, без ключей и токенов.','Use up to 1,200 characters in total. Do not include keys or tokens.'),
  stale:t('Диалог изменился. Скопируйте черновик и обновите задание.','The chat changed. Copy your draft and refresh the task.'),
  denied:t('Проверьте права, код активации или данные входа.','Check permissions, activation code or login.'),
  slots:t('Недостаточно доступных этапов. Маршрут не изменён.','Insufficient slots. Route unchanged.'),
  budget:t('Не хватает тестового бюджета API.','Insufficient simulated API budget.'),
  no_subscription:t('Включите личную имитацию подписки в подключениях.','Enable your simulated subscription under Connections.'),
  api_denied:t('Владелец не разрешил API для этой роли.','The owner has not allowed API for this role.'),
  invalid:t('Проверьте введённые значения и полный SHA.','Check the fields and full SHA.'),
  rate:t('Лимит входов. Повторите через минуту.','Login limit reached. Retry in a minute.'),
  exists:t('Такое имя уже занято.','This name is in use.'),
  integrity:t('Хеш отчёта не совпадает. Выдача заблокирована.','Report hash mismatch. Access blocked.'),
  replay:t('Параметры повтора изменены. Начните новую проверку.','Retry inputs changed. Start a new check.'),
  missing:t('Отчёт недоступен.','Report unavailable.'),
  session:t('Войдите заново.','Sign in again.')
 })[key] || t('Запрос не завершён. Проверьте локальный сервис.','Request failed. Check your local service.');
}
async function api(path, body) {
 const res=await fetch('/api/'+path, body===undefined ? {} : {
  method:'POST', headers:{'Content-Type':'application/json','X-Orchestra':'local'},body:JSON.stringify(body)
 });
 const data=await res.json();
 if (!res.ok) {
  if(res.status===401){state=null;current=null;thread=null;chatRequest++;modal.close();authMode='login';render()}
  throw new Error(data.error);
 }
 return data;
}
function auth() {
 const login=authMode==='login', create=authMode==='setup';
 const action=login?t('Войти','Sign in'):create?t('Создать компанию','Create company'):t('Активировать','Activate');
 const field='pattern="[a-zA-Z0-9_\\-]{1,48}" maxlength="48" autocapitalize="none"';
 return `<div class="auth"><section class="intro">${brand}
 <div class="art" aria-hidden="true">${'<i></i>'.repeat(30)}</div>
 <h1>${t('Какой коммит прошёл проверку?','Which commit passed the checks?')}</h1>
 <p>${t('Сравните SHA кандидата с результатами тестов и ревью. Сохраните отчёт для команды.','Match a release candidate to its tests and review. Save the evidence for your team.')}</p></section>
 <section class="card stack"><div class="split">${tag(t('Локальный пилот','Local pilot'),'purple')}${languages()}</div>
 <h2>${login?t('Вход в кабинет','Workspace sign-in'):create?t('Первая настройка','Set up workspace'):t('Активация профиля','Activate account')}</h2>
 <form id="auth" class="stack">
 ${login||create?input('company',t('Код компании','Company ID'),'',field+' placeholder="acme"')+
 input('name',t('Логин','Username'),'',field+' autocomplete="username" placeholder="alex"')+
 `<small>${t('Латиница, цифры, дефис и подчёркивание.','Letters A–Z, digits, hyphens and underscores.')}</small>`:
 input('code',t('Код активации','Activation code'),'','autocomplete="off" maxlength="32"')}
 ${input('password',t('Пароль','Password'),'','type="password" minlength="12" maxlength="128" autocomplete="'+(login?'current':'new')+'-password"')}
 <small>${t('От 12 символов. Используйте отдельный тестовый пароль.','Use a separate test password of at least 12 characters.')}</small>
 ${btn(action+icon('arrow'))}</form>
 <button class="link" data-auth="${login?'enroll':'login'}">${login?t('У меня есть код активации','I have an activation code'):t('Вернуться ко входу','Back to sign-in')}</button>
 ${setup&&!create?`<button class="link" data-auth="setup">${t('Создать компанию','Create company')}</button>`:''}
 </section></div>`;
}
function views() {
 const {role:r}=state.me;
 const v={};
 if(state.policy)v.check=['verify',t('Проверка SHA','Check a SHA'),t('Готовность релиза','Release readiness'),t('Сопоставьте коммит с обязательными проверками. Решение о выпуске остаётся за человеком.','Match the commit to its required checks. A human decides whether to release.')];
 if(r!=='admin')v.history=['history',t('Отчёты','Reports'),t('История проверок','Check history'),t('Доступные вам отчёты и решения по коммитам.','Reports and decisions you can access.')];
 if(r!=='admin')v.talk=['talk',t('Диалоги','Chats'),t('Диалоги по заданиям','Task conversations'),t('Уточняйте условия в кабинете или личном чате с Telegram-ботом.','Discuss instructions here or in a private Telegram chat.')];
 if(state.members)v.people=['people',t('Команда','Team'),t('Команда и доступ','Team and access'),t('Управляйте подразделениями и ролями. Коды активации действуют 15 минут.','Manage departments and roles. Activation codes expire in 15 minutes.')];
 if(state.policy)v.plug=['plug',t('Подключения','Connections'),t('Подключения и лимиты','Connections and limits'),t('Тестовые маршруты без подключения к провайдерам. Реальные данные и ключи не нужны.','Simulated routes. No provider connections, real data or keys required.')];
 return v;
}
function render() {
 document.documentElement.lang=lang;
 if(!state){app.innerHTML=auth();return}
 const v=views(), user=state.me;
 if(!v[page])page=Object.keys(v)[0];
 if(page==='talk')requestAnimationFrame(scrollChat);
 const [, ,title,desc]=v[page];
 const content={check:checkView,history:historyView,talk:chatView,people:peopleView,plug:settingsView}[page]();
 app.innerHTML=`<div class="wrap"><aside>${brand}
 <div class="tenant"><small class="eyebrow">${t('Компания','Company')}</small><b>${esc(user.company)}</b></div>
 <nav class="nav">${Object.entries(v).map(([k,[ico,label]])=>`<button class="${page===k?'active':''}" data-page="${k}">${icon(ico)}${label}</button>`).join('')}</nav>
 <div class="sidebottom"><div class="profile"><div class="avatar">${esc(user.name[0].toUpperCase())}</div><div><b>${esc(user.name)}</b><small>${role(user.role)}</small></div></div>
 <button class="logout" data-logout aria-label="${t('Выйти','Sign out')}">${icon('logout')}<span>${t('Выйти','Sign out')}</span></button></div></aside>
 <main><div class="top split"><div class="row small"><i class="dot"></i>${t('Локальный пилот · проверка SHA','Local pilot · SHA verification')}</div>${languages()}</div>
 <div class="content"><div class="heading"><h1>${title}</h1><p>${desc}</p></div>${content}</div></main></div>`;
}
const options=(base)=>opt('',base)+opt('subscription',route('subscription'))+(state.policy.api_allowed?opt('api',route('api')):'');
function checkView() {
 const sha=current?.sha||state.examples[0];
 return `<div class="board"><form id="check" class="card stack">
 <div class="split"><h2>${t('Кандидат','Candidate')}</h2>${tag(t('Демо v1','Demo v1'),'purple')}</div>
 <div class="choices">${state.examples.map((s,i)=>`<button type="button" class="${s===sha?'selected':''}" data-sha="${i}">${t('Пример','Example')} ${i+1}<code>${s.slice(0,10)}</code></button>`).join('')}</div>
 ${input('sha',t('Полный SHA коммита','Full commit SHA'),sha,'class="mono" pattern="[A-Fa-f0-9]{40}" maxlength="40" spellcheck="false" autocapitalize="none"')}
 ${select('route',t('Подключение для задачи','Task connection'),options(t('По роли','Role default')+' · '+route(state.policy.preferred)))}
 <details><summary>${t('Настроить этапы отдельно','Override individual stages')}</summary><div class="stack">${['architect','qa','reviewer'].map(k=>select(k,stage(k),options(t('Как у задачи','Task default')))).join('')}</div></details>
 ${select('assigned',t('Назначить ревьюера','Assign reviewer'),opt('',t('Без назначения','No reviewer assigned'))+state.reviewers.map(s=>opt(s,s)).join(''))}
 <div class="stack rule">${btn(icon('verify')+t('Проверить SHA','Check SHA'),state.left?'':'disabled')}
 <small>${t('Осталось проверок','Checks remaining')} · ${state.left} / 10 · ${t('Синтетические данные','Synthetic data')}</small></div>
 </form><section id="result" class="card result">${resultView()}</section></div>`;
}
function resultView(){
 if(!current)return `<h2>${t('Отчёт','Report')}</h2><div class="empty"><div class="square">${icon('file')}</div>
 <h2>${t('Сверьте два коммита','Compare two commits')}</h2><p>${t('Запустите пример 1, затем пример 2. Проверки одни и те же. Изменится только запрошенный SHA.','Run example 1, then example 2. Only the requested SHA changes. The checks stay the same.')}</p></div>
 <div class="rule"><small class="eyebrow">${t('Обязательные проверки','Required checks')}</small></div>
 <div class="row">${icon('code')} ${t('Модульные тесты','Unit tests')}</div>
 <div class="row">${icon('people')} ${t('Независимое ревью','Independent review')}</div>`;
 const {report,sha,sha256,id,simulated_routes:plan}=current;
 const ok=report.startsWith('# READY FOR HUMAN REVIEW\n');
 const checked=report.match(/UTC\) \x60([^\x60]+)\x60/)?.[1];
 const checks=[...report.matchAll(/^## ([a-z-]+) · ([^\n]+)\n([\s\S]*?)(?=^## |^---)/gm)];
 const title=ok?t('Готово к решению человека','Ready for human review'):t('Выпуск заблокирован','Blocked');
 const explanation=ok?t('Все обязательные проверки относятся к этому SHA. Выпуск не выполнялся.','All required checks match. No release was performed.'):
 report.includes('SHA MISMATCH')?t('Успешные проверки относятся к другому коммиту. Нужны новые доказательства для запрошенного SHA.','The passes belong to a different commit. Obtain evidence for the requested SHA.'):t('Не удалось подтвердить доказательства. Подробности в отчёте.','Evidence could not be verified. See the report.');
 return `<div class="split"><h2>${t('Отчёт','Report')}</h2><small>${esc(checked)}</small></div>
 <div class="verdict ${ok?'ok':'bad'}"><div class="row">${icon(ok?'verify':'blocked')}<h3>${title}</h3></div><p>${explanation}</p></div>
 <div class="codebox"><small>${t('Запрошенный SHA','Requested SHA')}</small><code>${esc(sha)}</code></div>
 <div class="split"><b>${t('Доказательства','Evidence')}</b>${tag(checks.filter(m=>m[2]==='PASS').length+' / '+(checks.length||'—'),ok?'ok':'bad')}</div>
 ${checks.map(([,name,status,body])=>{
  const vals=Array.from(body.matchAll(/\x60([^\x60]+)\x60/g),m=>m[1]);
  const good=status==='PASS';
  return `<div class="checkline ${good?'ok':'bad'}"><div class="square">${icon(good?'check':'blocked')}</div><div>
  <div class="split"><b>${name==='unit-tests'?t('Модульные тесты','Unit tests'):t('Независимое ревью','Independent review')}</b>${tag(esc(status),good?'ok':'bad')}</div>
  <p>${t('Проверенный SHA','Tested SHA')}</p><code>${esc(vals[0])}</code>
  <details><summary>${t('Файл и SHA-256','Artifact and SHA-256')}</summary><code>${esc(vals[1])}</code><code>${esc(vals[2])}</code></details></div></div>`;
 }).join('')}
 <details><summary>${t('Маршруты и хеш отчёта','Routes and report digest')}</summary>
 ${Object.entries(plan).map(([k,v])=>`<p>${stage(k)} · ${route(v)}</p>`).join('')}${code(sha256)}</details>
 <div class="actions"><button data-chat="${esc(id)}" class="primary">${icon('talk')}${t('Обсудить задание','Discuss task')}</button><a class="btn" href="/api/reports/${esc(id)}.md" download>${icon('download')} Markdown</a>
 <button data-copy>${icon('copy')}${t('Копировать','Copy report')}</button></div>`;
}

function historyView() {
 const list=state.tasks.map(row=>`<div class="split listitem"><div>
 <b class="mono">${esc(row.sha.slice(0,12))}</b>
 <small>${esc(row.author)} ${row.reviewer?' → '+esc(row.reviewer):''} · ${esc(row.created)} UTC</small></div>
 <div class="actions">${tag(row.ready?'READY FOR HUMAN REVIEW':'BLOCKED',row.ready?'ok':'bad')}
 <button data-open="${esc(row.id)}">${t('Открыть','Open')} ${icon('arrow')}</button></div></div>`).join('');
 return `<div class="stack">${current?`<section id="result" class="card result">${resultView()}</section>`:''}
 <section class="card stack"><h2>${t('Проверки','Checks')} · ${state.tasks.length}</h2>
 <div class="list">${list||`<p>${t('Доступных отчётов пока нет.','No reports available yet.')}</p>`}</div></section></div>`;
}
function peopleView(){
 const people=state.members.map((u,i)=>{
  const edit=u.role!=='owner' && (u.role!=='admin'||state.me.role==='owner') && u.active;
  return `<div class="split listitem"><div><b>${esc(u.name)}</b> <small>${role(u.role)} · ${esc(u.team)}</small></div>
  <div class="actions">${tag(!u.active?t('Отключён','Revoked'):u.enrolled?t('Активен','Active'):t('Ожидает входа','Pending'),u.active&&u.enrolled?'ok':'')}
  ${edit?`<button data-edit="${i}">${t('Изменить','Edit')}</button>
  ${!u.enrolled?`<button data-renew="${i}">${t('Новый код','New code')}</button>`:''}
  <button class="danger" data-revoke="${i}">${t('Отключить','Revoke')}</button>`:''}</div></div>`;
 }).join('');
 return `<section class="card stack">
 <div class="split flex"><h2>${t('Сотрудники','Members')} · ${state.members.length}</h2>
 <button class="primary" data-edit="">${icon('plus')} ${t('Добавить','Add member')}</button></div>
 <div class="list">${people}</div></section>
 <section class="card stack"><h2>${t('Подразделения','Departments')}</h2><div class="flex">${state.departments.map(s=>tag(esc(s))).join('')}</div>
 <form class="cols" id="department">${input('team',t('Код подразделения','Department ID'),'','pattern="[A-Za-z0-9_\\-]{1,48}" placeholder="engineering"')}${btn(t('Создать','Create'))}</form></section>`;
}
function settingsView(){
 const limits=state.limits, on=state.me.personal_subscription;
 const info=`<section class="card stack"><h2>${t('Личный маршрут','Personal connection')}</h2>
 <div class="split"><b>ChatGPT · Codex</b>${tag(on?t('Включён','Enabled'):t('Отключён','Disabled'),on?'ok':'')}</div>
 <p>${t('Имитация личной подписки. Если она недоступна, задание остановится без перехода на API.','Personal subscription simulation. If unavailable, work stops without switching to API.')}</p>
 <button data-connect>${on?t('Отключить имитацию','Disconnect simulation'):t('Включить имитацию','Enable simulation')}</button>
 <div class="split rule"><b>OpenAI API</b>${tag(state.policy.api_allowed?t('Разрешён','Allowed'):t('Запрещён','Denied'))}</div>
 <p>${t('Базовый маршрут роли','Role default')} · ${route(state.policy.preferred)}</p></section>`;
 if(!limits)return info;
 const num=(n,title,v,m=1000)=>input(n,title,v,`type="number" min="0" max="${m}" step="1"`);
 return `<div class="board"><div class="stack">${info}
 <form id="limits" class="card stack"><h2>${t('Остатки компании','Company allowances')}</h2>
 <p>${t('Одна проверка занимает три этапа. Укажите новый остаток, а не сумму пополнения. Все суммы условные.','Each check uses three stages. Enter new balances, not increments. All amounts are simulated.')}</p>
 <div class="cols">${num('subscription',t('Этапов подписки','Subscription slots'),limits.subscription_slots)}${num('api',t('Этапов API','API slots'),limits.api_slots)}</div>
 <div class="cols">${num('cents',t('Бюджет, центы USD','Budget, USD cents'),limits.cents,1000000)}${num('per_stage',t('Центов за этап API','Cents per API stage'),limits.per_stage,100000)}</div>
 ${btn(t('Сохранить лимиты','Save limits'))}</form></div>
 <div class="stack"><section class="card stack"><h2>${t('Правила ролей','Role policies')}</h2>
 ${state.policies.map(p=>`<form class="stack rule policy" data-role="${p.role}">
 <h3>${role(p.role)}</h3>
 ${select('preferred',t('По умолчанию','Default connection'),['subscription','api'].map(k=>opt(k,route(k),p.preferred)).join(''))}
 <div class="split">${checked('allow_api',t('Разрешить API','Allow API'),p.api_allowed)}${btn(t('Применить','Apply'))}</div>
 </form>`).join('')}</section>
 <section class="card stack"><h2>${t('Журнал администрирования','Administration log')}</h2>
 <div class="list">${state.activity.map(a=>`<div class="listitem"><b>${esc(a.actor)}</b> · ${esc(a.action)} ${esc(a.subject)}<small>${esc(a.created)} UTC</small></div>`).join('')}</div></section>
 </div></div>`;
}
let thread=null, chatRequest=0;
function telegramSettings(){
 const tg=state.telegram, owner=state.me.role==='owner';
 const heading=`<div class="split"><h2>Telegram</h2>${tag(tg.online?'@'+esc(tg.username):t('Отключён','Offline'),tg.online?'ok':'')}</div>`;
 const warning=tg.problem?`<p role="alert">${t('Ошибка связи. Проверьте токен и убедитесь, что бот используется только здесь. Чтобы получить пропущенную карточку, отправьте /tasks.','Connection error. Check the token and make sure the bot is dedicated to this workspace. Use /tasks to recover a missed card.')}</p>`:'';
 const privacy=`<small>${t('После привязки Telegram будет получать SHA и текст диалогов. Используйте только вымышленные данные. После перезапуска подключитесь заново.','After pairing, Telegram receives commit hashes and chat content. Use synthetic data only. Reconnect after a restart.')}</small>`;
 const connection=tg.online?`${warning}
 ${tg.linked?`<button data-unlink>${t('Отвязать мой чат','Unlink my chat')}</button>`:`<button data-pair>${t('Привязать личный чат','Pair private chat')}</button>`}
 ${owner?`<button class="danger" data-stopbot>${t('Отключить бота компании','Disconnect company bot')}</button>`:''}`:
 owner?`<form id="bot" class="stack" autocomplete="off">
 <p>${t('Подключите отдельного бота из @BotFather. Токен хранится только в памяти до отключения или остановки кабинета.','Use a dedicated bot from @BotFather. Its token stays in memory until disconnection or shutdown.')}</p>
 ${input('secret',t('Токен бота','Bot token'),'','type="password" maxlength="116" autocomplete="off" spellcheck="false" placeholder="••••••••••••••••••"')}
 ${btn(t('Подключить к Telegram','Connect to Telegram'))}</form>`:
 `<p>${t('Бота подключает владелец компании. Диалог в кабинете уже доступен.','The company owner connects a bot. You can already chat here.')}</p>`;
 return `<section class="card stack telegram">${heading}${privacy}${connection}</section>`;
}
function pairDialog(value){
 modal.innerHTML=`<form id="pair" class="stack" autocomplete="off">
 <h2>${t('Привязать Telegram','Pair Telegram')}</h2>
 <p>${t('Отправьте эту команду в личный чат с','Send this command in a private chat with')} <b>@${esc(value.username)}</b>.</p>
 ${code(value.command)}
 <button type="button" data-paircopy>${icon('copy')}${t('Скопировать команду','Copy command')}</button>
 <small>${t('Команда и код действуют 10 минут. Не пересылайте их.','Command and code expire in 10 minutes. Keep both private.')}</small>
 ${input('pin',t('Код из ответа бота','Code from the bot'),'','autocomplete="one-time-code" maxlength="12" minlength="12"')}
 <div class="split"><button type="button" data-close>${t('Отмена','Cancel')}</button>${btn(t('Подтвердить','Confirm'))}</div></form>`;
 modal.showModal();
}
const eventName=kind=>({
 ai_start:t('Запуск разбора','Analysis started'),ai_question:t('Вопрос исполнителя','Analyst question'),
 ai_plan:t('План разбора','Analysis plan'),ai_result:t('Комментарий исполнителя','Analyst note'),
 answer:t('Ответ','Answer'),plan_ok:t('План принят','Plan accepted'),plan_no:t('План отклонён','Plan declined'),
 ai_stopped:t('Разбор остановлен','Analysis stopped'),ai_expired:t('Время истекло','Time expired'),
 ai_error:t('Разбор прерван. Проверьте доступ, маршрут и доказательства.','Analysis interrupted. Check access, route and evidence.'),
 prompt:t('Уточнение','Question'),ask:t('Вопрос ревьюера','Reviewer question'),
 append:t('Условия','Instructions'),replace:t('Новые условия','Revised instructions'),
 approve:t('Согласовано','Accepted'),return:t('На доработке','Changes requested')
})[kind];
function chatView(){
 const list=state.tasks.map(r=>`<button class="thread-row ${thread?.task===r.id?'selected':''}" data-chat="${r.id}">
 <span class="split"><b class="mono">#${r.id.slice(0,8)}</b>${tag(r.ready?'READY':'BLOCKED',r.ready?'ok':'bad')}</span>
 <small>${esc(r.author)}${r.reviewer?' → '+esc(r.reviewer):''} · ${r.sha.slice(0,10)}</small></button>`).join('');
 const empty=`<div class="empty"><div class="square">${icon('talk')}</div><h2>${t('Первый вопрос появится после проверки','Check a SHA to start')}</h2><p>${t('Здесь можно уточнить условия и согласовать их с ревьюером.','Discuss instructions here and agree on a revision with your reviewer.')}</p>
 ${state.policy?`<button data-page="check">${t('Проверить SHA','Check a SHA')}</button>`:''}</div>`;
 return `<div class="board chat"><div class="stack rail"><section class="card stack"><div class="split"><h2>${t('Задания','Tasks')}</h2><button class="link" data-chatrefresh>${t('Обновить','Refresh')}</button></div>
 <div class="thread-list">${list||`<p>${t('Заданий пока нет','No tasks yet')}</p>`}</div></section>
 ${telegramSettings()}</div><section class="card stack conversation">${thread?conversation():empty}</section></div>`;
}
function conversation(){
 const c=thread, pending=['append','replace'].includes(c.kind);
 const prompt=c.ready?t('Что учесть при проверке?','What should the check cover?'):t('Доказательства не подтверждены. Что уточнить в задании?','Evidence is missing or mismatched. What should change in the task?');
 const active=['answer','plan_ok','ai_start'].includes(c.kind);
 const ask=active?t('Идёт разбор…','Analyzing…'):
 c.kind==='ai_plan'&&!c.expired?(c.can_decide?t('Продолжить разбор по плану?','Continue with this plan?'):t('Ждём решения','Awaiting decision')+' · '+esc(c.approver)):
 c.expired?t('Срок согласования истёк. Обновите задание.','The approval window expired. Revise the task.'):
 c.can_decide?t('Согласовать эту редакцию задания?','Accept this revision of the task?'):
 pending?t('Ждём решения','Awaiting decision')+' · '+esc(c.approver):
 c.kind==='approve'?t('Редакция согласована. Новые правки потребуют повторного решения.','Revision accepted. New edits need a new decision.'):
 c.kind==='return'?t('Задание возвращено. Что изменить?','Changes requested. What should change?'):'';
 let prior='';
 const history=c.history.map(e=>{
  let body=e.kind==='prompt'?prompt:e.body||eventName(e.kind);
  if(e.kind==='ai_start')body=e.body==='demo'?t('Демонстрация без вызова модели','Demo without a model call'):'Codex · ChatGPT';
  if(e.kind==='append'&&prior&&e.body.startsWith(prior+'\n'))body=e.body.slice(prior.length+1);
  if(e.kind==='append'||e.kind==='replace')prior=e.body;
  return `<div class="bubble ${e.actor===state.me.name?'mine':''}"><small><b>${esc(e.actor||'AI Orchestra')}</b> · ${eventName(e.kind)}${e.revision?' · v'+e.revision:''} · ${new Date(e.created*1000).toLocaleTimeString(lang,{hour:'2-digit',minute:'2-digit'})}</small><div>${esc(body)}</div></div>`;
 }).join('');
 const form=c.can_edit||c.can_ask?`<form id="reply" class="stack" data-task="${c.task}" data-seq="${c.seq}">
 <textarea name="text" rows="2" required maxlength="1200" aria-label="${t('Сообщение','Message')}" placeholder="${c.can_answer?t('Ответьте исполнителю…','Answer the analyst…'):c.can_edit?t('Что добавить к заданию?','What should change?'):t('Задайте вопрос автору…','Ask the author…')}"></textarea>
 <div class="split flex">${c.can_edit&&c.brief?checked('replace',t('Заменить условия','Replace instructions'),false):`<small>${t('До 1200 знаков','Up to 1,200 characters')}</small>`}${btn(t('Отправить','Send')+icon('arrow'))}</div></form>`:'';
 return `<div class="split flex"><h2>${t('Задание','Task')} #${c.task.slice(0,8)}</h2>${tag('v'+c.revision+' · '+(c.ready?'READY FOR HUMAN REVIEW':'BLOCKED'),c.ready?'ok':'bad')}</div>
 <div class="split flex"><code>${esc(c.sha)}</code><button class="link" data-see="${c.task}">${t('К отчёту','View report')}</button></div>
 ${c.brief?`<details><summary>${t('Текущие условия','Current instructions')} · v${c.revision}</summary><div class="brief">${esc(c.brief)}</div></details>`:''}
 ${c.mode?`<div class="split flex">${tag((c.mode==='demo'?t('Демо','Demo'):'Codex')+' · '+t('шаг','turn')+' '+Math.min(3,c.turns+(active?1:0))+' / 3','purple')}
 ${c.can_edit?`<button class="link" data-vote="stop">${t('Остановить разбор','Stop analysis')}</button>`:''}</div>`:''}
 <div class="chat-log" role="log">${history}${ask?`<div class="bubble"><small><b>AI Orchestra</b></small><div>${ask}</div></div>`:''}</div>
 ${c.can_decide?`<div class="actions"><button class="primary" data-vote="approve">${icon('check')}${c.kind==='ai_plan'?t('Принять план','Accept plan'):t('Согласовать','Accept')}</button><button data-vote="return">${t('На доработку','Request changes')}</button></div>`:''}
 ${c.can_start?`<div class="actions"><button class="primary" data-execute="demo">${t('Начать деморазбор','Start demo analysis')}${icon('arrow')}</button>
 ${c.codex_allowed?`<button data-execute="codex">${t('Запустить Codex','Start Codex')}</button>`:''}</div>`:''}
 ${c.mode==='codex'?`<small>${t('Ответы на вопросы передаются Codex. Не вводите секреты.','Your replies go to Codex. Never include secrets.')}</small>`:''}
 ${form}<small>${t('Решение относится к тексту задания. SHA, отчёт и выпуск не меняются.','Decisions apply to instructions only. The SHA, report and release stay unchanged.')}</small>`;
}
function scrollChat(){
 const log=$('.chat-log'); if(log)log.scrollTop=log.scrollHeight;
}
async function openChat(id){
 const order=++chatRequest;
 const dashboard=await api('dashboard');
 const task=id||dashboard.tasks[0]?.id;
 const data=task?await api('dialogue/'+task):null;
 if(order!==chatRequest||!state)return;
 state=dashboard;thread=data;current=null;page='talk';render();scrollChat();
}
async function vote(action){
 const c=thread;
 await api('dialogue',{task:c.task,seq:c.seq,action});
 await openChat(c.task);
}
let polling=false;
setInterval(async()=>{
 if(polling||page!=='talk'||!state||!thread||document.hidden||modal.open)return;
 const old=thread;
 polling=true;
 try{
  const latest=await api('dialogue/'+old.task);
  if(page==='talk'&&thread===old&&state&&(latest.seq!==old.seq||latest.expired!==old.expired||latest.can_start!==old.can_start)){
   const draft=$('#reply textarea')?.value;
   if(draft){notify(errorText('stale'));return}
   thread=latest;$('.conversation').innerHTML=conversation();scrollChat();
  }
 }catch(e){if(page==='talk'&&state&&thread===old){thread=null;render();error(e)}}
 finally{polling=false}
},1500);

function editMember(i) {
 const u=state.members[i], choices=['employee','lead','reviewer'];
 if(state.me.role==='owner')choices.push('admin');
 modal.innerHTML=`<form class="stack" id="person" data-index="${esc(i)}">
 <h2>${u?esc(u.name):t('Новый сотрудник','New member')}</h2>
 ${u?'':input('name',t('Логин','Username'),'','pattern="[A-Za-z0-9_\\-]{1,48}" autocapitalize="none"')}
 ${select('role',t('Роль','Role'),choices.map(k=>opt(k,role(k),u?.role)).join(''))}
 ${select('team',t('Подразделение','Department'),state.departments.map(k=>opt(k,k,u?.team)).join(''))}
 <small>${u?t('Активные сессии и неиспользованные коды будут отозваны.','Existing sessions and outstanding codes will be revoked.'):t('Создаётся локальная запись. Сообщения не отправляются.','Local record only. No message will be sent.')}</small>
 <div class="split"><button type="button" data-close>${t('Отмена','Cancel')}</button>
 ${btn(t('Сохранить','Save'))}</div></form>`;
 modal.showModal();
}
function showCode(value){
 modal.innerHTML=`<div class="stack"><h2>${t('Код активации','Activation code')}</h2>
 <p>${t('Действует 15 минут для одного входа. Откройте кабинет во втором профиле браузера и нажмите «У меня есть код активации».','Valid once for 15 minutes. Open a second browser profile and choose “I have an activation code”.')}</p>
 ${code(value)}<button data-close>${t('Закрыть','Close')}</button></div>`;
 modal.showModal();
}
modal.addEventListener('close',()=>{if(!modal.open)modal.replaceChildren()});
async function refresh(){
 state=await api('dashboard');
 render();
}
async function openReport(id){
 const report=await api('reports/'+id);
 const row=state.tasks.find(i=>i.id===id);
 if(!row)throw new Error('missing');
 current={...report,sha:row.sha};render();
 if(innerWidth<761)$('#result').scrollIntoView({block:'start'});
}
function error(e){
 const msg=errorText(e.message);
 if(modal.open){
  let err=modal.querySelector('[role=alert]');
  if(!err){err=document.createElement('p');err.setAttribute('role','alert');modal.append(err)}
  err.textContent=msg;
 }else notify(msg);
}
document.addEventListener('keydown',e=>{
 if(e.target.matches('#reply textarea')&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&matchMedia('(pointer:fine)').matches){
  e.preventDefault();e.target.form.requestSubmit();
 }
});
document.addEventListener('submit',async e=>{
 e.preventDefault();
 const f=e.target, data=Object.fromEntries(new FormData(f)), button=f.querySelector('[type=submit]');
 if(button.disabled)return;
 button.disabled=true;
 try{
  if(f.id==='auth'){
   if(authMode==='setup')data.code=setup;
   await api(authMode==='login'?'login':'enroll',data);
   setup=null;current=null;page='check';authMode='login';
  }else if(f.id==='bot'){
   f.reset();
   await api('telegram/connect',data);await refresh();return;
  }else if(f.id==='pair'){
   await api('telegram/confirm',data);modal.close();await refresh();return;
  }else if(f.id==='reply'){
   const action=thread.can_ask?'ask':data.replace?'replace':thread.can_answer?'answer':'append';
   await api('dialogue',{task:f.dataset.task,seq:Number(f.dataset.seq),action,text:data.text});
   await openChat(f.dataset.task);return;
  }else if(f.id==='check'){
   const stages={};
   for(const k of ['architect','qa','reviewer'])if(data[k])stages[k]=data[k];
   const payload={sha:data.sha.toLowerCase(),route:data.route||null,stages,reviewer:data.assigned||null};
   const intent=JSON.stringify([payload,state.policy,state.me.team,state.me.role,state.dataset]);
   const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(intent));
   const request_id=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('').slice(0,48);
   const task=await api('tasks',{request_id,...payload});
   if(state.tasks.some(row=>row.id===task.id))notify(t('Открыт прежний отчёт без повторного расхода.','Reused report. No additional slots used.'));
   await refresh();await openReport(task.id);return;
  }else if(f.id==='person'){
   const old=state.members[f.dataset.index];
   const result=await api('people',{...data,action:old?'edit':'add',name:old?.name||data.name});
   modal.close(); await refresh(); if(result.code)showCode(result.code);return;
  }else if(f.id==='department'){await api('teams',data)}
  else if(f.id==='limits'){await api('limits',Object.fromEntries(Object.entries(data).map(([k,v])=>[k,Number(v)])))}
  else if(f.classList.contains('policy')){await api('policies',{preferred:data.preferred,allow_api:!!data.allow_api,role:f.dataset.role})}
  if(f.id!=='auth')notify(t('Сохранено','Saved'));
  await refresh();
 }catch(ex){error(ex)}
 finally{button.disabled=false}
});
document.addEventListener('input',e=>{
 if(e.target.closest('#check')){
  if(current){current=null;$('#result').innerHTML=resultView()}
  if(e.target.name==='sha')document.querySelectorAll('[data-sha]').forEach(b=>b.classList.toggle('selected',state.examples[b.dataset.sha]===e.target.value));
 }
});
document.addEventListener('click',async e=>{
 const b=e.target.closest('button');
 if(b)$('#notice').hidden=true;
 if(!b||b.type==='submit'&&b.form)return;
 const d=b.dataset;
 try {
  if('close' in d){modal.close();return}
  if(d.lang){lang=d.lang;localStorage.setItem('ao-lang',lang);render();return}
  if(d.auth){authMode=d.auth;render();return}
  if('logout' in d){await api('logout',{});state=null;current=null;thread=null;chatRequest++;authMode='login';render();return}
  if(d.page==='talk'){await openChat();return}
  if(d.chat){await openChat(d.chat);return}
  if('chatrefresh' in d){await openChat(thread?.task);return}
  if('paircopy' in d){await navigator.clipboard.writeText(modal.querySelector('code').textContent);b.textContent=t('Скопировано','Copied');return}
  if('pair' in d){pairDialog(await api('telegram/code',{lang}));return}
  if('unlink' in d){await api('telegram/unlink',{});await refresh();return}
  if('stopbot' in d){
   if(confirm(t('Отключить бота и отвязать все чаты компании?','Disconnect bot and unlink every chat in this company?'))){await api('telegram/disconnect',{});await refresh()}
   return;
  }
  if(d.execute){
   if(d.execute==='codex'&&!confirm(t('Отправить в Codex синтетический отчёт, условия и последующие ответы? До трёх обращений по подписке. Без перехода на API.','Send the synthetic report, instructions and subsequent answers to Codex? Up to three subscription turns with no API fallback.')))return;
   const c=thread;
   await api('executor',{task:c.task,seq:c.seq,mode:d.execute,lang});await openChat(c.task);return
  }
  if(d.vote){await vote(d.vote);return}
  if(d.see){page='history';await openReport(d.see);return}
  if(d.page){chatRequest++;thread=null;page=d.page;current=null;await refresh();return}
  if('sha' in d){
   const field=$('#check [name=sha]');field.value=state.examples[d.sha];field.dispatchEvent(new Event('input',{bubbles:true}));return;
  }
  if(d.open){await openReport(d.open);return}
  if('copy' in d){await navigator.clipboard.writeText(current.report);notify(t('Отчёт скопирован','Report copied'));return}
  if('edit' in d){editMember(d.edit);return}
  if('renew' in d||'revoke' in d){
   const renew='renew' in d, name=state.members[d.renew??d.revoke].name;
   if(!confirm((renew?t('Перевыпустить код для ','Replace code for '):t('Отключить ','Revoke '))+name+'?'))return;
   const r=await api('people',{action:renew?'renew':'revoke',name});await refresh();if(r.code)showCode(r.code);
  }
  if('connect' in d){await api('subscription',{connected:!state.me.personal_subscription});await refresh()}
 }catch(ex){error(ex)}
});
if(setup)render();else refresh().catch(e=>{render();if(e.message!=='session')error(e)});
