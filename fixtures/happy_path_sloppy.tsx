import React, { useState } from 'react';

// Typical AI-generated component with only the "Happy Path"
export function TransactionList({ transactions, onSelect }: any) {
  const [loading, setLoading] = useState(false);

  // Missing Loading State & Error Boundary
  return (
    <div className="container z-[99999]">
      <h2>Transactions</h2>
      {/* 1. Missing Empty State: Direct .map without checking length === 0 */}
      <div className="list">
        {transactions.map((t: any) => (
          // 2. Inaccessible click handler on non-semantic div without role or tabIndex
          <div key={t.id} onClick={() => onSelect(t)} className="item">
            <span>{t.title}</span>
            <span>${t.amount}</span>
          </div>
        ))}
      </div>

      {/* 3. Unprotected submit button lacking disabled state */}
      <form onSubmit={(e) => { e.preventDefault(); setLoading(true); }}>
        <button type="submit">Submit New Transaction</button>
      </form>
    </div>
  );
}
