#!/usr/bin/env python3
"""
Script to create the DynamoDB table for storing prompt ARNs.

This creates a table named 'prompt_management' with:
- Primary key: prompt_name (String)
- Billing mode: On-demand (PAY_PER_REQUEST)
"""

import boto3
from botocore.exceptions import ClientError


def create_prompt_management_table(table_name='prompt_management', region='us-east-1'):
    """
    Create a DynamoDB table for storing prompt names and their ARNs.

    Args:
        table_name (str): Name of the DynamoDB table to create
        region (str): AWS region where the table should be created

    Returns:
        bool: True if table was created or already exists, False on error
    """
    dynamodb = boto3.client('dynamodb', region_name=region)

    try:
        # Create the table
        response = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {
                    'AttributeName': 'prompt_name',
                    'KeyType': 'HASH'  # Partition key
                }
            ],
            AttributeDefinitions=[
                {
                    'AttributeName': 'prompt_name',
                    'AttributeType': 'S'  # String
                }
            ],
            BillingMode='PAY_PER_REQUEST'  # On-demand billing
        )

        print(f"Creating table '{table_name}'...")

        # Wait for the table to be created
        waiter = dynamodb.get_waiter('table_exists')
        waiter.wait(TableName=table_name)

        print(f"✓ Table '{table_name}' created successfully!")
        print(f"  ARN: {response['TableDescription']['TableArn']}")
        print(f"  Status: {response['TableDescription']['TableStatus']}")
        return True

    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceInUseException':
            print(f"ℹ Table '{table_name}' already exists.")

            # Get table description to show info
            try:
                response = dynamodb.describe_table(TableName=table_name)
                print(f"  ARN: {response['Table']['TableArn']}")
                print(f"  Status: {response['Table']['TableStatus']}")
                print(f"  Item count: {response['Table'].get('ItemCount', 'N/A')}")
            except Exception as desc_error:
                print(f"  (Could not retrieve table details: {desc_error})")

            return True
        else:
            print(f"✗ Error creating table: {e}")
            return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False


def main():
    """Main function to create the DynamoDB table."""
    print("=" * 60)
    print("DynamoDB Table Setup for Prompt Management")
    print("=" * 60)
    print()

    success = create_prompt_management_table()

    print()
    if success:
        print("Setup complete! You can now run load_prompts.py")
    else:
        print("Setup failed. Please check your AWS credentials and permissions.")
        print("Required permissions:")
        print("  - dynamodb:CreateTable")
        print("  - dynamodb:DescribeTable")
    print()


if __name__ == "__main__":
    main()
