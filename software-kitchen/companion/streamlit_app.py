"""Optional local reader UI. Run with: python -m streamlit run streamlit_app.py."""
import json
import os
from pathlib import Path
import sys

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import learning_app as lesson


ROOT = Path(os.environ.get('SOFTWARE_KITCHEN_DATA_DIR',
                          str(Path(__file__).resolve().parent / '.factory' / 'streamlit')))
LAB_NAMES = {'feature': 'Feature · add a waiting list', 'bug': 'Bug · repair duplicate promotions'}


def run_action(job_id, action):
    try:
        result = lesson.perform(ROOT, job_id, action)
        block = lesson.active_block(result)
        st.session_state['phase'] = lesson.PHASES[lesson.BLOCKS[block]['phase']]
        st.session_state[f'block_{lesson.BLOCKS[block]["phase"]}'] = block
        st.session_state['notice'] = f'Action recorded. Completed state: {result["state"]}.'
        st.session_state.pop('action_error', None)
    except (ValueError, RuntimeError, OSError) as exc:
        st.session_state['action_error'] = str(exc)


def change_run():
    st.session_state.pop('action_error', None)
    st.session_state.pop('notice', None)


def show_tests(view):
    records = view['records']
    st.subheader('TDD evidence')
    st.caption('The build executes its complete sequence in one action. These are recorded results from real test runs. Selecting a checkpoint does not rerun tests or pause the builder.')
    if not records:
        st.info('Run the build to produce baseline, RED and GREEN evidence.')
        return
    st.dataframe([{'Checkpoint': r['label'].upper(), 'Result': r['state'],
                   'Tests': r['result']['tests_run'],
                   'Failures': len(r['result']['failures']),
                   'Errors': len(r['result']['errors'])} for r in records], hide_index=True)
    index = st.selectbox('Inspect a recorded checkpoint', range(len(records)),
                         format_func=lambda i: f'{i + 1}. {records[i]["label"].upper()} · {records[i]["state"]}',
                         key=f'checkpoint_{view["job"]["id"]}_{view["job"]["attempts"]["build"]}')
    record = records[index]
    if record['label'] == 'red':
        st.info('Expected RED: four assertion failures expose the missing behavior. Import errors, skipped tests and unrelated failures do not satisfy this checkpoint.')
    st.code(record['output'], language='text')
    st.caption(f'Recorded: {record["recorded_at"]} · exit {record["exit_code"]} · Python {record["python"]}')
    with st.expander('Checkpoint content identity and test details'):
        st.json({key: value for key, value in record.items() if key != 'output'})
    with st.expander('Code change: authored starter to current candidate'):
        st.caption('This diff shows the current candidate, not the historical code at the selected checkpoint. The builder applies supplied teaching checkpoints; no model wrote this change.')
        st.code(view['code_diff'] or 'No code difference from the starter.', language='diff')


def show_gates(view):
    st.subheader('What permits advancement?')
    for name, gate in view['gates'].items():
        st.write(f'**{name} — {gate["status"]}**')
        st.caption(gate['detail'])
    if view['job']['state'] == 'BLOCKED':
        st.error('This run is blocked. Its remaining test results do not authorize advancement.')
    review = view['job'].get('review')
    if review and review['findings']:
        st.write('**Reviewer findings (authored simulation)**')
        st.json(review['findings'])
    with st.expander('Verification and review evidence'):
        st.json({'verification': view['job']['verification'], 'review': review,
                 'approval': view['job']['approval']})


def main():
    st.set_page_config(page_title='The Software Kitchen · Learning Lab', page_icon='📖', layout='wide')
    st.html('''<style>
    :root { --kitchen-ink: #102b33; --kitchen-cream: #f4f0e4; --kitchen-gold: #e7b85b; --kitchen-teal: #39b3a5; }
    .kitchen-hero {background:var(--kitchen-ink);color:var(--kitchen-cream);padding:2rem 2.4rem;border-radius:16px;margin-bottom:1.6rem;}
    .kitchen-hero .eyebrow {color:var(--kitchen-gold);letter-spacing:.15em;font-size:.78rem;font-weight:700;}
    .kitchen-hero h1 {color:var(--kitchen-cream);font-size:2.5rem;line-height:1.15;padding:.6rem 0;}
    .kitchen-hero p {margin:0;max-width:48rem;line-height:1.6;}
    @media(max-width:640px) {.kitchen-hero {padding:1.4rem;} .kitchen-hero h1 {font-size:1.9rem;}}
    </style><div class="kitchen-hero"><div class="eyebrow">THE SOFTWARE KITCHEN · INTERACTIVE COMPANION</div>
    <h1>Prepare. Prove. Deliver.</h1><p>Follow a feature or a bug through the factory. Inspect each role, the tests it runs, and the evidence that lets work advance.</p></div>''')
    with st.sidebar:
        st.header('Your learning lab')
        kind = st.selectbox('Choose a lab', list(LAB_NAMES), format_func=LAB_NAMES.get, key='kind')
        scenario = st.selectbox('Choose a scenario', list(lesson.SCENARIOS),
                                format_func=lesson.SCENARIOS.get, key='scenario')
        attempts = st.number_input('Maximum attempts per stage', min_value=1, max_value=5, value=3, step=1)
        st.caption('Three attempts means three calls total, including the first. Restarting preserves the budget.')
        if st.button('Start a new run', type='primary', use_container_width=True):
            job = lesson.create_run(ROOT, kind, scenario, int(attempts))
            st.session_state['run_choice'] = job['id']
            st.session_state['phase'] = lesson.PHASES[0]
            st.session_state['block_0'] = 'Plan'
            st.session_state.pop('action_error', None)
            st.session_state.pop('notice', None)
            st.rerun()
        st.divider()
        jobs = lesson.list_runs(ROOT)
        if jobs:
            lookup = {job['id']: job for job in jobs}
            if st.session_state.get('run_choice') not in lookup:
                st.session_state['run_choice'] = jobs[0]['id']
            job_id = st.selectbox('Resume a saved run', list(lookup),
                                  format_func=lambda key: f'{key} · {lookup[key]["state"]}', key='run_choice', on_change=change_run)
        st.caption('Local teaching app: real Python tests; simulated agents, PRs, approval, merge and release. No model key or GitHub credentials.')
        st.caption('Saved runs stay on this computer. This app is intended for one local learner, not an authenticated shared service.')
        st.link_button('Companion repository', 'https://github.com/TheStoneSpain/software-kitchen-companion')
    if not jobs:
        st.subheader('One request. Three stages. Inspectable evidence.')
        for column, title, detail in zip(st.columns(3), lesson.PHASES,
                ['Understand the ticket and acceptance criteria.',
                 'Observe TDD, verification and the review decision.',
                 'Open a fake PR, then make separate simulated lifecycle decisions.']):
            with column, st.container(border=True):
                st.markdown(f'### {title}')
                st.write(detail)
        st.info('Choose Feature or Bug in the sidebar, then start a new run.')
        return
    view = lesson.inspect_run(ROOT, job_id)
    job = view['job']
    columns = st.columns(3)
    columns[0].metric('Lab', 'Feature' if job['kind'] == 'feature' else 'Bug')
    columns[1].metric('Completed state', job['state'])
    columns[2].metric('Stage attempts used', sum(job['attempts'].values()))
    st.caption(f'Run: {job_id} · Scenario: {lesson.SCENARIOS[job["scenario"]]} · All remote operations: SIMULATED')
    if job['reason']:
        st.warning(job['reason'])
    if st.session_state.get('action_error'):
        st.error(st.session_state['action_error'])
    action = lesson.next_action(job)
    if action:
        st.button(action[1], type='primary', key='advance', on_click=run_action, args=(job_id, action[0]))
        if action[0] != 'step':
            st.caption('Explicit learning action. It changes only the local simulation; it grants no real approval or deployment authority.')
    elif job['state'] == 'BLOCKED':
        st.info('Inspect the reason, evidence and attempt history. Start a new run after investigating; this run keeps its original budget and history.')
    else:
        st.success('The simulated release is complete. Review or download the evidence below.')
    phase = st.radio('Explore a stage', lesson.PHASES, horizontal=True, key='phase')
    phase_index = lesson.PHASES.index(phase)
    choices = [name for name, block in lesson.BLOCKS.items() if block['phase'] == phase_index]
    selected = st.radio('Explore a block', choices, horizontal=True, key=f'block_{phase_index}')
    block = lesson.BLOCKS[selected]
    left, right = st.columns([1.2, 1])
    with left, st.container(border=True):
        st.subheader(selected)
        st.write(f'**Who acts:** {block["actor"]}')
        st.write(f'**Input:** {block["input"]}')
        st.write(f'**Action:** {block["action"]}')
        st.write(f'**Output:** {block["output"]}')
    with right, st.container(border=True):
        st.subheader('The gate')
        st.write(block['gate'])
        st.caption(f'Read alongside {block["chapter"]} of the book.')
        st.caption('Exploring a block never advances the factory. Use the action button above to execute the next permitted operation.')
    if phase_index == 0:
        st.subheader('Accepted teaching ticket')
        st.json(view['plan']['ticket'] if view['plan'] else lesson.workers.ticket(job['kind']))
        st.caption('This bounded lesson uses an authored ticket. Planning validates that ticket; it does not invent requirements.')
    elif phase_index == 1:
        tests_tab, gates_tab = st.tabs(['TDD results', 'Review gates'])
        with tests_tab:
            show_tests(view)
        with gates_tab:
            show_gates(view)
    else:
        show_gates(view)
        st.subheader('Fake PR and lifecycle')
        if view['remote']:
            st.json(view['remote'])
        else:
            st.info('No PR exists yet. Publication requires current verification and a passing review.')
    with st.expander('Attempts and persisted event history'):
        st.dataframe([{'Stage': stage, 'Used': count, 'Limit': job['max_attempts']}
                       for stage, count in job['attempts'].items()], hide_index=True)
        st.dataframe([{'Event': e['seq'], 'Time (UTC)': e['at'], 'Kind': e['kind'],
                       'Detail': json.dumps(e['detail'])} for e in view['events']], hide_index=True)
    st.download_button('Download this run’s evidence', json.dumps(view, indent=2),
                       file_name=f'{job_id}-evidence.json', mime='application/json')


if __name__ == '__main__':
    main()
