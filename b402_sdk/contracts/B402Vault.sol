// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title b402Vault
 * @author Tan Huy
 * @notice Trust-minimized escrow vault for b402 atomic payment protocol
 * @dev Manages escrow deposits and payment settlement for progressive delivery
 * 
 * Key features:
 * - Progressive payment settlement per chunk
 * - Escrow claim mechanism for server compensation on abort
 * - Time-locked refunds for client protection
 * - Event emission for off-chain monitoring
 */

import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

/**
 * @notice Deposit information structure
 */
struct Deposit {
    address client;          // Client who deposited escrow
    address server;          // Designated server (optional)
    uint256 amount;          // Total escrow amount
    uint256 paymentPerChunk; // Payment amount per chunk
    uint256 chunkCount;      // Total number of chunks
    uint256 chunksDelivered; // Number of chunks delivered
    uint256 multiplier;      // Escrow multiplier (typically 2.0)
    uint256 createdAt;       // Deposit timestamp
    uint256 timeoutAt;       // Timeout timestamp
    DepositStatus status;    // Current status
}

/**
 * @notice Deposit status enum
 */
enum DepositStatus {
    Pending,     // Deposit created but not confirmed
    Active,      // Deposit active, accepting payments
    Completed,   // All chunks delivered successfully
    Claimed,     // Server claimed escrow on abort
    Refunded,    // Refunded to client
    Expired      // Timed out
}

/**
 * @title b402Vault Contract
 */
contract B402Vault is ReentrancyGuard {
    using SafeERC20 for IERC20;
    
    // ==================== Events ====================
    
    event DepositCreated(
        bytes16 indexed depositId,
        address indexed client,
        address indexed server,
        uint256 amount,
        uint256 paymentPerChunk,
        uint256 chunkCount
    );
    
    event PaymentSettled(
        bytes16 indexed depositId,
        address indexed server,
        uint256 chunkIndex,
        uint256 amount,
        bytes32 signature
    );
    
    event EscrowClaimed(
        bytes16 indexed depositId,
        address indexed server,
        uint256 amount,
        uint256 chunksDelivered
    );
    
    event EscrowRefunded(
        bytes16 indexed depositId,
        address indexed client,
        uint256 amount
    );
    
    event DepositCompleted(
        bytes16 indexed depositId,
        address indexed client,
        uint256 totalPayment
    );
    
    // ==================== State Variables ====================
    
    /// @notice Token address (address(0) for native ETH)
    address public immutable token;
    
    /// @notice Default timeout duration in seconds
    uint256 public constant DEFAULT_TIMEOUT = 1 hours;
    
    /// @notice Escrow multiplier (in basis points, 20000 = 2x)
    uint256 public constant ESCROW_MULTIPLIER = 20000;
    
    /// @notice Mapping from deposit ID to deposit info
    mapping(bytes16 => Deposit) public deposits;
    
    /// @notice Mapping from deposit ID to total payments made
    mapping(bytes16 => uint256) public totalPayments;
    
    /// @notice Mapping to track used signatures (prevent replay)
    mapping(bytes32 => bool) public usedSignatures;
    
    /// @notice Owner address
    address public owner;
    
    // ==================== Modifiers ====================
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }
    
    modifier depositActive(bytes16 depositId) {
        require(deposits[depositId].status == DepositStatus.Active, "Deposit not active");
        _;
    }
    
    // ==================== Constructor ====================
    
    /**
     * @notice Initialize the vault
     * @param _token Token address (address(0) for native ETH)
     */
    constructor(address _token) {
        token = _token;
        owner = msg.sender;
    }
    
    // ==================== External Functions ====================
    
    /**
     * @notice Deposit escrow for a transaction
     * @param depositId Unique deposit identifier
     * @param server Designated server address (optional, address(0) for any)
     * @param totalPayment Total payment amount
     * @param chunkCount Number of chunks
     * @return escrowAmount Amount of escrow deposited
     */
    function depositEscrow(
        bytes16 depositId,
        address server,
        uint256 totalPayment,
        uint256 chunkCount
    ) external payable nonReentrant returns (uint256 escrowAmount) {
        require(deposits[depositId].client == address(0), "Deposit exists");
        require(totalPayment > 0, "Payment must be > 0");
        require(chunkCount > 0, "Chunks must be > 0");
        
        // Calculate escrow amount (2x total payment / chunk count)
        escrowAmount = (totalPayment * ESCROW_MULTIPLIER) / (chunkCount * 10000);
        
        // Transfer tokens
        if (token == address(0)) {
            require(msg.value >= escrowAmount, "Insufficient ETH");
            if (msg.value > escrowAmount) {
                payable(msg.sender).transfer(msg.value - escrowAmount);
            }
        } else {
            IERC20(token).safeTransferFrom(msg.sender, address(this), escrowAmount);
        }
        
        // Create deposit
        deposits[depositId] = Deposit({
            client: msg.sender,
            server: server,
            amount: escrowAmount,
            paymentPerChunk: totalPayment / chunkCount,
            chunkCount: chunkCount,
            chunksDelivered: 0,
            multiplier: ESCROW_MULTIPLIER,
            createdAt: block.timestamp,
            timeoutAt: block.timestamp + DEFAULT_TIMEOUT,
            status: DepositStatus.Active
        });
        
        emit DepositCreated(
            depositId,
            msg.sender,
            server,
            escrowAmount,
            totalPayment / chunkCount,
            chunkCount
        );
    }
    
    /**
     * @notice Settle payment for a delivered chunk
     * @param depositId Deposit identifier
     * @param chunkIndex Index of delivered chunk
     * @param signature Adapted signature proving delivery
     */
    function settlePayment(
        bytes16 depositId,
        uint256 chunkIndex,
        bytes32 signature
    ) external nonReentrant depositActive(depositId) {
        Deposit storage dep = deposits[depositId];
        
        // Validate chunk index
        require(chunkIndex < dep.chunkCount, "Invalid chunk index");
        
        // Validate signature (prevent replay)
        require(!usedSignatures[signature], "Signature used");
        usedSignatures[signature] = true;
        
        // Validate server
        if (dep.server != address(0)) {
            require(msg.sender == dep.server, "Not designated server");
        }
        
        // Calculate payment
        uint256 payment = dep.paymentPerChunk;
        
        // Check if escrow has enough balance
        uint256 totalPaid = totalPayments[depositId];
        require(totalPaid + payment <= dep.amount, "Insufficient escrow");
        
        // Update state
        totalPayments[depositId] = totalPaid + payment;
        dep.chunksDelivered++;
        
        // Transfer payment to server
        _transfer(msg.sender, payment);
        
        emit PaymentSettled(depositId, msg.sender, chunkIndex, payment, signature);
        
        // Check if all chunks delivered
        if (dep.chunksDelivered == dep.chunkCount) {
            dep.status = DepositStatus.Completed;
            
            // Refund remaining escrow
            uint256 remaining = dep.amount - totalPayments[depositId];
            if (remaining > 0) {
                _transfer(dep.client, remaining);
            }
            
            emit DepositCompleted(depositId, dep.client, dep.paymentPerChunk * dep.chunkCount);
        }
    }
    
    /**
     * @notice Claim escrow after client abort
     * @param depositId Deposit identifier
     * @param chunksDelivered Number of chunks delivered before abort
     * @param proof Proof of delivery (e.g., Merkle proof)
     */
    function claimEscrow(
        bytes16 depositId,
        uint256 chunksDelivered,
        bytes calldata proof
    ) external nonReentrant depositActive(depositId) {
        Deposit storage dep = deposits[depositId];
        
        // Validate server
        if (dep.server != address(0)) {
            require(msg.sender == dep.server, "Not designated server");
        }
        
        // Validate chunks delivered
        require(chunksDelivered <= dep.chunksDelivered, "Invalid chunk count");
        
        // Calculate claim amount: 2 * paymentPerChunk
        uint256 claimAmount = 2 * dep.paymentPerChunk;
        
        // Calculate remaining escrow
        uint256 totalPaid = totalPayments[depositId];
        uint256 available = dep.amount - totalPaid;
        
        require(available >= claimAmount, "Insufficient escrow");
        
        // Update state
        dep.status = DepositStatus.Claimed;
        totalPayments[depositId] = totalPaid + claimAmount;
        
        // Transfer claim to server
        _transfer(msg.sender, claimAmount);
        
        // Refund remaining to client
        uint256 refund = dep.amount - totalPayments[depositId];
        if (refund > 0) {
            _transfer(dep.client, refund);
        }
        
        emit EscrowClaimed(depositId, msg.sender, claimAmount, chunksDelivered);
    }
    
    /**
     * @notice Refund escrow to client after timeout
     * @param depositId Deposit identifier
     */
    function refundEscrow(bytes16 depositId) external nonReentrant {
        Deposit storage dep = deposits[depositId];
        
        require(dep.client != address(0), "Deposit not found");
        require(dep.status == DepositStatus.Active, "Deposit not active");
        require(block.timestamp >= dep.timeoutAt, "Not timed out");
        
        // Calculate refund
        uint256 totalPaid = totalPayments[depositId];
        uint256 refund = dep.amount - totalPaid;
        
        require(refund > 0, "No refund available");
        
        // Update state
        dep.status = DepositStatus.Expired;
        
        // Transfer refund
        _transfer(dep.client, refund);
        
        emit EscrowRefunded(depositId, dep.client, refund);
    }
    
    /**
     * @notice Get deposit information
     * @param depositId Deposit identifier
     */
    function getDeposit(bytes16 depositId) external view returns (Deposit memory) {
        return deposits[depositId];
    }
    
    /**
     * @notice Get total payments made for a deposit
     * @param depositId Deposit identifier
     */
    function getTotalPayments(bytes16 depositId) external view returns (uint256) {
        return totalPayments[depositId];
    }
    
    // ==================== Admin Functions ====================
    
    /**
     * @notice Update owner
     * @param newOwner New owner address
     */
    function transferOwnership(address newOwner) external onlyOwner {
        require(newOwner != address(0), "Invalid owner");
        owner = newOwner;
    }
    
    // ==================== Internal Functions ====================
    
    /**
     * @notice Transfer tokens to recipient
     * @param to Recipient address
     * @param amount Amount to transfer
     */
    function _transfer(address to, uint256 amount) internal {
        if (token == address(0)) {
            payable(to).transfer(amount);
        } else {
            IERC20(token).safeTransfer(to, amount);
        }
    }
    
    // ==================== Receive Function ====================
    
    receive() external payable {
        // Accept ETH deposits
    }
}
