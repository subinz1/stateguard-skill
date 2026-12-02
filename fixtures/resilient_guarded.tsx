import React, { useState } from 'react';

// Hardened production component adhering to the 6 Laws of Resilient UI
export function ResilientTransactionList({ transactions, isLoading, error, onSelect }: any) {
  const [isSubmitting, setIsSubmitting] = useState(false);

  // 1. Loading State Guard
  if (isLoading) {
    return <div className="skeleton-loader" aria-busy="true">Loading transactions...</div>;
  }

  // 2. Error State Guard
  if (error) {
    return (
      <div className="error-banner" role="alert">
        <p>Failed to load transactions: {error.message}</p>
        <button type="button" onClick={() => window.location.reload()}>Retry</button>
      </div>
    );
  }

  // 3. Empty State Guard
  if (!transactions || transactions.length === 0) {
    return (
      <div className="empty-state">
        <p>No transactions yet. Create your first transaction to get started.</p>
      </div>
    );
  }

  return (
    <div className="container">
      <h2>Transactions</h2>
      <ul className="list">
        {transactions.map((t: any) => (
          <li key={t.id}>
            {/* 4. Accessible semantic interactive element */}
            <button
              type="button"
              onClick={() => onSelect(t)}
              className="item-button"
            >
              <span>{t.title}</span>
              <span>${t.amount}</span>
            </button>
          </li>
        ))}
      </ul>

      {/* 5. Protected form submission button */}
      <form onSubmit={(e) => { e.preventDefault(); setIsSubmitting(true); }}>
        <button type="submit" disabled={isSubmitting}>
          {isSubmitting ? 'Submitting...' : 'Submit New Transaction'}
        </button>
      </form>
    </div>
  );
}
