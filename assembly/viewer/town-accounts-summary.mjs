const rows = [
  ['Appropriated','appropriation'],
  ['Assessment revenue received','assessmentRevenue'],
  ['Assessment refunds paid','assessmentRefunds'],
  ['Restricted grant revenue received','restrictedRevenue'],
  ['Budget spending paid','spending'],
  ['Other town wallet credits','otherWalletCredits'],
  ['Other town wallet payments','otherWalletPayments'],
  ['Transfer fees paid by the town','transferFees'],
  ['Outstanding authorized spending','commitments'],
  ['Outstanding authorized transfer fees','committedFees'],
  ['Restricted funds remaining','restrictedBalance'],
  ['Restricted funds committed','restrictedCommitted'],
];
const numbers = new Intl.NumberFormat();

function money(raw, currency) {
  const value = BigInt(raw);
  if (currency === 'CC') return `${numbers.format(value)} CC`;
  const digits = value < 0n ? -value : value;
  return `${currency} ${value < 0n ? '−' : ''}${numbers.format(digits / 100n)}.${String(digits % 100n).padStart(2, '0')}`;
}

export function townAccountsSummary(doc, statement) {
  function element(tag, text) {
    const node = doc.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  const report = element('section');
  report.setAttribute('aria-label', 'Town accounts summary');
  report.append(element('h3', statement.town), element('p', `${statement.starts} to ${statement.through} · UTC`),
    element('p', 'Cash received, spending paid and the town’s regular wallet activity.'));
  for (const totals of statement.totals) {
    const entries = element('dl');
    for (const [caption, key] of rows) {
      if (totals[key] !== undefined && (totals.currency === 'CC' || !key.startsWith('otherWallet'))) {
        entries.append(element('dt', caption), element('dd', money(totals[key], totals.currency)));
      }
    }
    if (totals.currency === 'CC' && statement.wallet) {
      entries.append(element('dt', 'Town regular wallet at opening'), element('dd', money(statement.wallet.opening, 'CC')),
        element('dt', 'Town regular wallet at close'), element('dd', money(statement.wallet.closing, 'CC')));
    }
    report.append(element('h4', totals.currency), entries);
  }
  if (statement.id) report.append(element('p', `Published ${new Date(statement.issuedAt).toLocaleString()}`),
    element('p', `Statement reference ${statement.id}`));
  return report;
}
