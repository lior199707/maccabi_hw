import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, within } from '@testing-library/react';
import { mockEvaluationReport } from '../api/mockResponses';
import { EvaluationDashboard } from './EvaluationDashboard';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function renderDashboard() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <EvaluationDashboard />
    </QueryClientProvider>,
  );
}

describe('EvaluationDashboard', () => {
  const fetchMock = vi.fn<typeof fetch>();

  beforeEach(() => {
    fetchMock.mockReset();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('shows a loading state first', () => {
    fetchMock.mockReturnValue(new Promise(() => undefined));
    renderDashboard();
    expect(screen.getByText('Loading evaluation report...')).toBeInTheDocument();
  });

  it('renders the headline numbers and labelled tables', async () => {
    fetchMock.mockResolvedValue(jsonResponse(mockEvaluationReport));
    renderDashboard();

    const metrics = await screen.findByLabelText('Headline metrics');
    expect(within(metrics).getByText('160')).toBeInTheDocument();
    expect(within(metrics).getByText('254')).toBeInTheDocument();
    expect(within(metrics).getByText('77.2%')).toBeInTheDocument();
    expect(within(metrics).getByText('86.8%')).toBeInTheDocument();
    expect(within(metrics).getByText('66.9%')).toBeInTheDocument();
    expect(within(metrics).getByText('88.2%')).toBeInTheDocument();

    const exposure = screen.getByRole('table', { name: 'Recall by training exposure' });
    expect(within(exposure).getByText('Code has a training example')).toBeInTheDocument();

    const flags = screen.getByRole('table', { name: 'Precision by manual-handling flag' });
    expect(within(flags).getByText('Manual handling')).toBeInTheDocument();
    expect(within(flags).getByText('Auto-coded')).toBeInTheDocument();

    const calibration = screen.getByRole('table', { name: 'Score calibration' });
    expect(within(calibration).getByText('n/a')).toBeInTheDocument();
    expect(within(calibration).getByText('Labelled example')).toBeInTheDocument();

    expect(screen.getByRole('table', { name: 'Ground truth audit' })).toBeInTheDocument();
    expect(screen.getByText('V0382')).toBeInTheDocument();
  });

  it('shows the empty state when no report exists (404)', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ detail: 'No evaluation report' }, 404));
    renderDashboard();
    expect(
      await screen.findByText('No evaluation report yet. Run the evaluate_visits job.'),
    ).toBeInTheDocument();
  });

  it('shows an error alert on failure', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ detail: 'Server broke' }, 500));
    renderDashboard();
    expect(await screen.findByRole('alert')).toHaveTextContent('Server broke');
  });
});
