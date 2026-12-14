import { render, screen, within } from '@testing-library/react';
import { mockLabelledPrediction, mockLlmPrediction, mockVisit } from '../api/mockResponses';
import { PredictionResults } from './PredictionResults';

describe('PredictionResults', () => {
  it('shows the empty state when there are no predictions', () => {
    render(<PredictionResults predictions={[]} visit={null} />);
    expect(screen.getByText('No codes suggested')).toBeInTheDocument();
  });

  it('shows the summary and no comparison for a free note', () => {
    render(
      <PredictionResults predictions={[mockLabelledPrediction, mockLlmPrediction]} visit={null} />,
    );
    expect(screen.getByText('2 codes, 1 needs manual handling')).toBeInTheDocument();
    expect(screen.queryByText('Missed physician codes')).not.toBeInTheDocument();
    expect(screen.queryByText('Matches physicians')).not.toBeInTheDocument();
  });

  it('compares predictions with the physician codes of a picked visit', () => {
    render(
      <PredictionResults
        predictions={[mockLabelledPrediction, mockLlmPrediction]}
        visit={mockVisit}
      />,
    );

    expect(screen.getByText('Matches physicians')).toBeInTheDocument();
    expect(screen.getByText('Not in physician codes')).toBeInTheDocument();

    const missed = screen.getByRole('list', { name: 'Missed physician codes' });
    expect(within(missed).getByText('H52.4')).toBeInTheDocument();
    expect(within(missed).getByText('I10')).toBeInTheDocument();
    expect(within(missed).queryByText('E87.6')).not.toBeInTheDocument();

    const table = screen.getByRole('table', { name: 'Codes by physician' });
    expect(within(table).getByText('DR_C')).toBeInTheDocument();
  });

  it('skips the comparison for an unlabelled visit', () => {
    render(
      <PredictionResults
        predictions={[mockLabelledPrediction]}
        visit={{ ...mockVisit, physician_codes: {} }}
      />,
    );
    expect(screen.queryByText('Matches physicians')).not.toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });
});
