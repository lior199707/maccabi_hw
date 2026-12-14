import { render, screen, within } from '@testing-library/react';
import { mockLabelledPrediction, mockLlmPrediction } from '../api/mockResponses';
import { PredictionCard } from './PredictionCard';

describe('PredictionCard', () => {
  it('shows code, description, score meter, method and non-null details', () => {
    render(<PredictionCard prediction={mockLabelledPrediction} physicianMatch={null} />);

    const card = screen.getByRole('article', { name: 'Code E87.6' });
    expect(within(card).getByText('E87.6')).toBeInTheDocument();
    expect(within(card).getByText(mockLabelledPrediction.description)).toBeInTheDocument();
    expect(within(card).getByText('Labelled example')).toBeInTheDocument();
    expect(within(card).getByText('Similarity to a physician-coded visit')).toBeInTheDocument();
    expect(within(card).getByRole('meter')).toHaveAttribute('aria-valuenow', '93');
    expect(within(card).getByText('V0412')).toBeInTheDocument();
    expect(within(card).queryByText('Reasoning')).not.toBeInTheDocument();
    expect(within(card).queryByText('Diagnosis term')).not.toBeInTheDocument();
  });

  it('preserves line breaks in the evidence and sets dir auto', () => {
    render(<PredictionCard prediction={mockLabelledPrediction} physicianMatch={null} />);
    const evidence = screen.getByText((_, element) => element?.tagName === 'BLOCKQUOTE');
    expect(evidence).toHaveAttribute('dir', 'auto');
    expect(evidence).toHaveClass('whitespace-pre-line');
    expect(evidence.textContent).toBe(mockLabelledPrediction.evidence);
  });

  it('shows the manual handling badge only when needs_review is true', () => {
    const { rerender } = render(
      <PredictionCard prediction={mockLlmPrediction} physicianMatch={null} />,
    );
    expect(screen.getByText('Manual handling')).toBeInTheDocument();
    expect(screen.getByText(/below the review threshold/)).toBeInTheDocument();
    expect(screen.queryByText('Auto-coded')).not.toBeInTheDocument();
    expect(screen.getByText('LLM vote agreement')).toBeInTheDocument();
    expect(screen.getByText('The note describes allergic conjunctivitis.')).toBeInTheDocument();
    expect(screen.getByText('#2')).toBeInTheDocument();

    rerender(<PredictionCard prediction={mockLabelledPrediction} physicianMatch={null} />);
    expect(screen.queryByText('Manual handling')).not.toBeInTheDocument();
    expect(screen.getByText('Auto-coded')).toBeInTheDocument();
  });

  it('marks the physician comparison result', () => {
    const { rerender } = render(
      <PredictionCard prediction={mockLabelledPrediction} physicianMatch={true} />,
    );
    expect(screen.getByText('Matches physicians')).toBeInTheDocument();

    rerender(<PredictionCard prediction={mockLabelledPrediction} physicianMatch={false} />);
    expect(screen.getByText('Not in physician codes')).toBeInTheDocument();
  });
});
