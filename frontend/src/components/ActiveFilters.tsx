import { motion, AnimatePresence } from 'framer-motion';
import './ActiveFilters.css';

interface Filter {
  id: number;
  type: string;
  value: any;
  description: string;
}

interface ActiveFiltersProps {
  filters: Filter[];
  onRemoveFilter: (filterId: number) => void;
  onClearAll: () => void;
}

export function ActiveFilters({ filters, onRemoveFilter, onClearAll }: ActiveFiltersProps) {
  // Filter out auto-managed filters (like exclude_selected)
  const userFilters = filters.filter(f => f.type !== 'exclude_selected');

  if (userFilters.length === 0) {
    return (
      <div className="active-filters-empty">
        <p>No filters applied yet</p>
      </div>
    );
  }

  return (
    <div className="active-filters">
      <div className="active-filters-header">
        <h4>Active Filters ({userFilters.length})</h4>
        <button onClick={onClearAll} className="clear-all-btn">
          Clear All
        </button>
      </div>

      <div className="filters-list">
        <AnimatePresence mode="popLayout">
          {userFilters.map((filter) => (
            <motion.div
              key={filter.id}
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              className="filter-item"
            >
              <div className="filter-content">
                <div className="filter-expression">
                  <span className="filter-type-badge">{filter.type}</span>
                  <span className="filter-description">{filter.description}</span>
                </div>
              </div>
              <button
                onClick={() => onRemoveFilter(filter.id)}
                className="remove-filter-btn"
                title="Remove this filter"
              >
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                  <path
                    d="M4 4l8 8M12 4l-8 8"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
              </button>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
}
